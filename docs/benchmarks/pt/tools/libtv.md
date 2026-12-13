[English](../../en/tools/libtv.md) | [简体中文](../../zh-CN/tools/libtv.md) | [Resumo Vídeo e Criação](../roundups/video-mcp-token-benchmark.md) | [Benchmark de 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Índice](../index.md)

# Benchmark de Tokens do LibTV MCP: 70 Ferramentas de Canvas, 38.413 Tokens/Rodada e por que Esquemas `$defs`/`oneOf` Resistem ao Corte Estático

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Conectar um agente de IA ao LibTV transforma a produção de vídeo multicena — roteiro, síntese de voz, fiação de nós no storyboard, geração de vídeo e exportação de linha do tempo — em um único canvas programável. Em uma estação criativa real, porém, **o `libtv` expõe 70 ferramentas distintas que somam 38.413 tokens de entrada em toda Rodada 1** (média de `549` tokens por ferramenta).

O que diferencia arquiteturalmente o `libtv` do `davinci-resolve` (`39.780` tokens brutos) é **o quanto o esquema estático minificado falha nele**. Enquanto o `davinci-resolve` encolhe `91,4%` (`39.780 → 3.411` minificado) quando as docstrings são removidas, **o `libtv` permanece teimosamente pesado em `38.413 → 23.787` tokens minificados — apenas `-38,1%` de redução, ainda `61×` maior que o micronúcleo dobrado de `387` tokens do `hardfence`**. Seu inchaço é estrutural: blocos `$defs` rigorosos gerados via Pydantic, discriminadores `oneOf`, expressões regulares de revisão `sha256` e contratos de formulário embutidos diretamente no JSON Schema.

> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo são avaliadas de forma justa com seus pontos fortes reais, compromissos e links de repositório; as limitações do próprio `hardfence` (apenas `stdio`, exigência de Python `>=3.11`, ausência de Web UI ou proxy HTTP/OAuth e truncamento rígido em `16KB` em vez de recodificação JSON sem perdas) são declaradas explicitamente, e todas as medições locais podem ser reproduzidas offline via `uvx hardfence mcp-audit`.

---

## Origem da Medição e Métricas Principais

- **Fonte de dados:** **Medição local em estação** (`local_measured`)
- **Referência de evidência:** Cache MCP local da estação Antigravity (`~/.gemini/antigravity-ide/mcp/libtv_libtv/*.json`, 70 definições de ferramentas em cache), medido de forma determinística pelo estimador de tokens do `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).
- **Rótulos de diagnóstico de inchaço:** `Verbose prose` (prosa verbosa), `Deep schemas` (esquemas profundos), `Redundant enums` (enumerações redundantes)

| Métrica | Valor Medido | Observações |
| :--- | :---: | :--- |
| **Ferramentas expostas (`tool_count`)** | **70** | Superfície completa de storyboard, grafo de nós, voz, agente e exportação |
| **Tokens brutos iniciais (`raw_tokens`)** | **38.413 tokens/rodada** | 2º servidor mais pesado na pilha residente diária de 5 servidores |
| **Média por ferramenta (`avg_tokens_per_tool`)** | **549 tokens** | Impulsionada por `$defs` aninhados e contratos de mutação de grafo |
| **Esquema estático minificado (`minified_tokens`)** | **38.413 → 23.787 tokens/rodada** | Economiza apenas **`-38,1%`** no formato minificado — JSON Schema estrutural resiste ao corte |
| **Compactado via `hardfence mcp-diet` (`folded_tokens`)** | **387 tokens/rodada** | Micronúcleo fixo `mcp_discover` + `mcp_invoke` (**`-99,0%`**) |

Na linha de base residente de 5 servidores medida offline (**193 ferramentas no total = `99.331` tokens/rodada → `387` tokens/rodada, `-99,6%`**), `libtv` (`70` / `38.413`) e `davinci-resolve` (`37` / `39.780`) respondem por quase quatro quintos do orçamento de partida a frio ao lado de `chrome-devtools` (`33` / `9.165`), `editroom` (`44` / `8.502`) e `gbrain` (`9` / `3.471`). Somar o `comfy-mcp` local (**39 ferramentas ≈ `19.341` tokens/rodada**) eleva a pilha de 6 servidores (`232` ferramentas) para `118.672` (`>118.000`) tokens por rodada.

---

## Análise Profunda da Arquitetura: Grafo de Canvas, `$defs` e Orquestração Assíncrona Durável

Ao contrário de servidores multiplexadores que escondem regras em prosa, o `libtv` expõe **70 ferramentas JSON Schema fortemente tipadas no estilo Pydantic** distribuídas em cinco camadas funcionais:

1. **Projeto, Roteiro e Continuidade (`create_project`, `create_script_v2`, `write_screenplay`, `check_continuity`, `read_project_context`)**
2. **Grafo de Nós no Canvas e Fiação de Arestas (`create_node`, `update_node`, `delete_node`, `read_node`, `manage_group`, `apply_asset_to_canvas`)**
3. **Descoberta de Modelos, Voz e Geração (`search_models`, `get_model`, `generate_video`, `generation_submit`, `design_voice`, `synthesize_speech`)**
4. **Supervisão de Agente Headless e Cartões Interativos (`run_agent`, `get_agent_status`, `steer_agent_run`, `ask_followup_questions`, `answer_agent_questions`)**
5. **Montagem de Timeline e Entrega Durável (`apply_timeline_edit`, `export_readiness`, `export_video`, `prepare_project_delivery`)**

Como o `libtv` valida mutações de grafo e jobs de mídia estritamente dentro do esquema — usando `$defs`, variantes `oneOf`, restrições `minLength`/`maxLength` e regexes como `sha256-[a-f0-9]{64}` para `expectedRevision` e `idempotencyKey` — remover descrições mal arranha seu peso central.

### As 5 Ferramentas Mais Pesadas do `libtv`

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Papel e Motores Estruturais do Inchaço |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `ask_followup_questions` | **2.049** | **1.466** | Renderiza cartões interativos de formulário estruturado (até 3 perguntas, prévias visuais, amostras de voz, ações secundárias de pular/atualizar, `skill_template_selection` com 12 candidatos). Define **6 `$defs` aninhados** (`FollowupAction`, `FollowupContext`, `FollowupFieldInput`, `FollowupOption`, `SecondaryAction`, `SkillTemplateIdentity`) com limites estritos, permanecendo em `1.466` tokens após minificado. |
| 2 | `export_video` | **1.994** | **1.306** | Submete jobs idempotentes e duráveis de composição/exportação (`clips`, `audio_tracks`, `subtitles`, `reuse_clip_node_key`, `resume_task_id`) usando **5 `$defs` aninhados** (`ExportAudioTrack`, `ExportClip`, `ExportTransition`, `SubtitleCue`, `SubtitleTrack`), normalização em milissegundos, transições mínimas `>=0.2s` e validação ASS `0.01s`. |
| 3 | `update_node` | **1.740** | **693** | Altera atomicamente parâmetros de nó, nome de exibição, conteúdo e **arestas direcionais do grafo** (`leftAdd`, `leftEnsure`, `leftRemove`, `rightAdd`, `rightEnsure`, `rightRemove`) protegidas por `expectedRevision`, `idempotencyKey` e execução durável `run=true`. |
| 4 | `create_node` | **1.609** | **618** | Cria nó no canvas, arestas direcionais `left`/`right` e coordenadas de grupo pai (`x`/`y`, `nodeType`, `model`, `params`, `idempotencyKey`, `run`), exigindo chamadas prévias a `search_models` + `get_model` para satisfazer `inputContract`. |
| 5 | `generate_video` | **1.385** | **689** | Valida (`run=false`) ou dispara (`run=true`) geração durável de vídeo com `startFrameNode`, `endFrameNode`, `referenceAudioNodes`, `referenceImageNodes`, `referenceVideoNodes` e interpolação `{{Node <nodeId>}}`. |

*(Logo atrás do Top 5: `prepare_project_delivery` com `1.343` brutos / `950` minificado; `run_agent` com `1.318` / `881`; `export_readiness` com `1.187` / `866`; e `apply_timeline_edit` com `1.166` / `1.046` — empacotando 10 esquemas `oneOf` distintos de edição de clipe para que a versão minificada corte apenas `120` tokens!)*

---

## Decomposição em Duas Camadas: Por que o `libtv` Sangra Antes e Durante a Geração

### Camada 1: Por que `$defs` Estruturais Exigem Dobramento, e Não Compactação Estática

Mesmo após executar `minify_tool_schema()`, as 70 ferramentas do `libtv` ainda ocupam `38.413 → 23.787` tokens minificados (`~12%` de uma janela de contexto de 200k) em toda rodada. Isso ocorre porque `ask_followup_questions` (`1.466` minificado), `export_video` (`1.306` minificado), `apply_timeline_edit` (`1.046` minificado) e `prepare_project_delivery` (`950` minificado) mantêm intactas suas árvores profundas de `$defs` e `oneOf`. Somente o dobramento preguiçoso BM25 (`hardfence mcp-diet`, top-k=4 esquemas por intenção) derruba a Rodada 1 de `38.413` para **`387` tokens (`-99,0%`)**, devolvendo a estrutura `$defs` completa sob demanda via `mcp_discover` para que `expectedRevision` e `ExportClip` nunca quebrem.

E assim como nos editores de vídeo desktop, **TTLs de 5 minutos do Prompt Cache expiram durante esperas AIGC**: aguardar 5–8 minutos por um lote multicena de `generate_video` ou execução de `run_agent` invalida o cache de prefixo, obrigando a próxima verificação de status a regravar `38.413` tokens (ou `99.331` tokens em múltiplos servidores).

### Camada 2: Polling da Trava de Escrita Única e Bola de Neve da Projeção do Canvas

A arquitetura de runtime do `libtv` amplia o crescimento do histórico de `tools/call` em três frentes:

1. **Trava de escritor único e polling de tarefas duráveis:** `run_agent` executa em modo headless segurando uma trava de escrita única no canvas, exigindo que o cliente consulte `get_agent_status`, `task_status` ou `get_web_operation_status` (reconciliando recibos de escrita `cop_` com IDs de tarefa). Cada payload de polling entra para o histórico em múltiplas rodadas.
2. **Despejos completos da projeção do canvas:** Chamar `read_project` ou `get_project_snapshot` retorna grafos de nós, listas de arestas direcionais, layouts de grupos, hashes de revisão e URLs de mídia persistidas. Reler snapshots após edições repete kilobytes de JSON de nós em todas as rodadas restantes.
3. **Consultas de contrato e pacotes de entrega:** Chamadas obrigatórias de `search_models` + `get_model` (descoberta de `inputContract`) antes de `create_node`, `ask_followup_questions` (até 12 candidatos de template) e `prepare_project_delivery` (até 100 itens e orçamento UTF-8 de `1 MiB`) acumulam respostas extensas no meio da sessão.

---

## Comparação Justa entre 6 Soluções para Redução de Tokens MCP

| Solução | Alvo Principal | Transportes e Runtime | Impacto Medido / Relatado | Pontos Fortes | Compromissos Honestos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1 (`tools/list`) | API gerenciada / `mcp_toolset` (0 proxy local) | Redução inicial de **~85%** ([Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)) | Zero configuração local; preserva fronteiras de prompt cache no servidor | Preso à Anthropic API e Claude Code (sem suporte em Cursor, Codex CLI ou Antigravity); não reduz despejos de canvas/polling na Camada 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Camada 1 + Camada 2 opcional (`--shrinkfit`) | `stdio`, `streamable-http`, `sse` + OAuth (Rust + Python/TS) | Redução de **70%–97%** nos esquemas; `--shrinkfit` limita `>20.000` chars | Ideal se seu endpoint MCP remoto roda em Streamable HTTP/SSE + OAuth; `--shrinkfit` recuperável | Requer binários nativos Rust/PyO3/napi-rs; sem auditoria offline de faturamento nem perícia de colapso de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1 + Segurança | `stdio`, `streamable-http`, `sse` (daemon Go + Web UI) | Alta redução inicial via BM25; contorna limites de 40 ferramentas do Cursor e 128 da OpenAI | Contorna o teto de 40 ferramentas do Cursor (o `libtv` sozinho tem **70** ferramentas!); quarentena TPA + varredura SARIF | Daemon + Web UI + aprovações de quarentena adicionam peso para criadores solo; sem compressão JSON sem perdas na Camada 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1 (Isolamento de Workspace) | `stdio`, `streamable-http`, `sse` (Node.js + Docker + BD) | Depende da granularidade manual dos Workspaces | Web GUI limpa separando Workspaces de Storyboard/AIGC de Workspaces de Programação | Pilha pesada Docker/Node.js + BD; dentro de um workspace ativo todas as **70** ferramentas do `libtv` (`38.413` tokens) ainda carregam integralmente; repositório aponta atrasos de manutenção |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Camada 2** (`tools/call`) | Apenas `stdio` (Python `terse-mcp`) | **59,1%** em payloads GitHub; **40%–80%+** em JSON verboso; **22,6%** em custos de resultado MCP | Serialização sem perdas `__terse_dict__` + `__terse_table__` comprime arrays repetitivos de `get_project_snapshot` / `search_models` | **Não** dobra esquemas iniciais de `tools/list` (`38.413` tokens/rodada seguem intactos salvo sob um dobrador de Camada 1) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(autor)* | Camada 1 + limite `16KB` + Auditoria | Apenas `stdio` (Python puro `>=3.11` stdlib, 0 deps) | **99,0%** no LibTV (`70` ferramentas, `38.413 → 387`); **99,6%** na pilha de 5 servidores (`99.331 → 387`) | 0 dependências externas e 0 chamadas de rede auditadas por AST; dobramento BM25 `<0.2ms` + perícia de cache `token-autopsy` | **Apenas `stdio`** (se conectar ao LibTV via HTTP/SSE remoto sem ponte stdio, use `mcp-compressor` ou `mcpproxy-go`); Python `>=3.11`; truncamento rígido em `16KB` (`16.384 B`) em vez de recodificação Terse sem perdas |

*Nota sobre o limite de 40 ferramentas no Cursor:* Como o `libtv` expõe **70 ferramentas** por conta própria, montá-lo diretamente junto a qualquer outro servidor ultrapassa facilmente limites do cliente (como o teto de 40 ferramentas do Cursor). Envolver o `libtv` atrás de um proxy dobrador (`mcp-diet`, `mcp-compressor` ou `mcpproxy-go`) reduz as ferramentas expostas para 2–5 meta-ferramentas.

---

## Autoauditoria em 60 Segundos e Guia de Decisão por Cenário

### Meça sua Pegada do LibTV e Multi-Servidor Offline

```bash
# 1. Inspecione a sobrecarga de tools/list por servidor e os esquemas mais pesados
uvx hardfence mcp-audit

# 2. Verifique se colapsos do cache de 5 min na geração ou despejos de snapshot custam mais
uvx hardfence autopsy --days 7

# 3. Dobre servidores stdio locais em .mcp.json para 387 tokens/rodada
uvx hardfence mcp-diet enable --config .mcp.json
```

### Guia de Decisão

- **LibTV conectado via Streamable HTTP / SSE / OAuth remoto:** Escolha **Atlassian Labs `mcp-compressor`** ou **`mcpproxy-go`** (o `hardfence` atualmente faz proxy apenas de transportes `stdio`).
- **Fluxo exclusivo em Claude Code / Anthropic API:** Ative `defer_loading: true` no `libtv` para evitar processos de proxy locais.
- **Arrays frequentes de `get_project_snapshot` / `search_models` em sessões longas de storyboard:** Empilhe o **Terse** abaixo do seu proxy dobrador de Camada 1 para comprimir listas de grafos de nós sem perdas.
- **Pilha criativa `stdio` local (LibTV + DaVinci Resolve + EditRoom) entre Cursor / Claude Code / Codex:** Use o **`hardfence`** para colapsar todas as 193 ferramentas residentes de `99.331` para `387` tokens/rodada (`-99,6%`) com zero dependências externas.

---

## Perguntas Frequentes (FAQ)

### 1. Por que o esquema estático minificado reduz o `libtv` apenas de `38.413 → 23.787` tokens (-38,1%)?
Porque o `libtv` codifica suas regras de domínio estruturalmente dentro de `$defs` de JSON Schema (`FollowupFieldInput`, `ExportClip`, `SubtitleCue`), discriminadores `oneOf` (`apply_timeline_edit`), listas de enumeração e regexes de revisão `sha256`, e não apenas em prosa. Mesmo no formato minificado (`38.413 → 23.787`), os campos estruturais permanecem — exigindo dobramento preguiçoso BM25 (`387` tokens/rodada) para alcançar redução de `-99,0%`.

### 2. Dobrar o `libtv` em `mcp_discover` + `mcp_invoke` quebra validações `$defs` como `expectedRevision` ou `ExportClip`?
Não. Quando o agente consulta `mcp_discover` para `"export video"` ou `"update canvas node"`, o `mcp-diet` devolve o esquema completo (incluindo `$defs` aninhados e regexes de `idempotencyKey`) apenas das ferramentas mais relevantes, em vez de pré-carregar todas as 70 ferramentas em todas as rodadas.

### 3. Por que sessões multicena no LibTV queimam tokens mesmo quando o modelo só chama `get_agent_status`?
Dois mecanismos se somam: toda espera de `run_agent` ou `generate_video` acima de 5 minutos expira o Prompt Cache, cobrando novamente `38.413` tokens de esquema (ou `99.331` na pilha de 5 servidores); enquanto isso, payloads repetidos de `read_project` / `get_project_snapshot` e polling de status continuam sendo reenviados nas rodadas seguintes.

### 4. O que acontece se `read_project` ou `prepare_project_delivery` exceder o limite de `16KB` do `hardfence`?
O `mcp-diet` trunca a saída deterministicamente em `16KB` (`16.384 B`) com orientação de paginação/refinamento (por exemplo, inspecionar um único nó via `read_node` em vez de despejar todo o canvas). Se você precisa explicitamente de compressão JSON sem perdas de todo o canvas acima de `16KB`, combine um dobrador de Camada 1 com **Terse** ou Atlassian `mcp-compressor --shrinkfit`.

---

## Benchmarks Relacionados e Navegação

- **Tabela Mestra Principal:** [Benchmark de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- **Resumo da Categoria:** [Benchmark de Tokens MCP de Vídeo e Criação](../roundups/video-mcp-token-benchmark.md)
- **Benchmarks Similares de Criação e AIGC:** [ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [EditRoom MCP](../tools/editroom.md)
- **Índice em Português:** [Índice de Benchmarks em Português](../index.md)
