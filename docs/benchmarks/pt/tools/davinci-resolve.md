[English](../../en/tools/davinci-resolve.md) | [简体中文](../../zh-CN/tools/davinci-resolve.md) | [Resumo Vídeo e Criação](../roundups/video-mcp-token-benchmark.md) | [Benchmark de 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Índice](../index.md)

# Benchmark de Tokens do DaVinci Resolve MCP: 37 Multiplexadores, 39.780 Tokens/Rodada e por que a Redução Estática o Quebra

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Conectar um agente de IA diretamente ao DaVinci Resolve da Blackmagic Design transforma a automação de pós-produção: você pode consultar propriedades de clipes em 32 faixas, verificar importações FCPXML, copiar correções de cor da página Color ou inspecionar mapeamentos de áudio Fairlight sem escrever scripts descartáveis em `DaVinciResolveScript`. O choque aparece quando você olha o medidor de tokens. Em uma estação de trabalho macOS real de edição, **o `davinci-resolve` sozinho consome 39.780 tokens de entrada na Rodada 1 em apenas 37 ferramentas** — uma média de **1.075 tokens por ferramenta**, uma das maiores densidades de esquema por ferramenta de todo o benchmark de 50 MCPs.

Mais importante ainda, o `davinci-resolve` expõe uma armadilha que invalida recomendações ingênuas de economia de tokens: **seu inchaço de esquema vive dentro de catálogos gigantescos de ações em inglês embutidos nas descrições em prosa**, e não em `$defs` ou aninhamento estrutural de JSON Schema. Cortar as descrições às cegas remove justamente os nomes de `action` e as regras de parâmetros de que o modelo precisa para operar o Resolve com segurança.

> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo são avaliadas de forma justa com seus pontos fortes reais, compromissos e links de repositório; as limitações do próprio `hardfence` (apenas `stdio`, exigência de Python `>=3.11`, ausência de Web UI ou proxy HTTP/OAuth e truncamento rígido em `16KB` em vez de recodificação JSON sem perdas) são declaradas explicitamente, e todas as medições locais podem ser reproduzidas offline via `uvx hardfence mcp-audit`.

---

## Origem da Medição e Métricas Principais

- **Fonte de dados:** **Medição local em estação** (`local_measured`)
- **Referência de evidência:** Cache MCP local da estação Antigravity (`~/.gemini/antigravity/mcp/davinci-resolve/*.json`, 37 definições de ferramentas em cache), medido de forma determinística pelo estimador de tokens do `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).
- **Rótulos de diagnóstico de inchaço:** `Verbose prose` (prosa verbosa), `Metadata noise` (ruído de metadados), `Tool sprawl` (proliferação de ferramentas)

| Métrica | Valor Medido | Observações |
| :--- | :---: | :--- |
| **Ferramentas expostas (`tool_count`)** | **37** | 37 endpoints multiplexadores de ações por domínio |
| **Tokens brutos iniciais (`raw_tokens`)** | **39.780 tokens/rodada** | Injetados no contexto do sistema a cada rodada sem cache |
| **Média por ferramenta (`avg_tokens_per_tool`)** | **1.075 tokens** | Maior média por ferramenta na pilha residente de 5 servidores |
| **Esquema estático minificado (`minified_tokens`)** | **39.780 → 3.411 tokens/rodada** | Redução de `-91,4%` no esquema minificado, *mas remove a documentação inline de ações* |
| **Compactado via `hardfence mcp-diet` (`folded_tokens`)** | **387 tokens/rodada** | Micronúcleo fixo `mcp_discover` + `mcp_invoke` (`-99,0%`) |

Na prática, o Resolve raramente roda isolado em uma estação de pós-produção. Na linha de base residente de 5 servidores medida offline (**193 ferramentas no total = `99.331` tokens/rodada → `387` tokens/rodada, `-99,6%`**), `davinci-resolve` (`37` / `39.780`) e `libtv` (`70` / `38.413`) respondem juntos por quase 79% da sobrecarga inicial de esquemas ao lado de `chrome-devtools` (`33` / `9.165`), `editroom` (`44` / `8.502`) e `gbrain` (`9` / `3.471`). Adicionar o `comfy-mcp` local (**39 ferramentas ≈ `19.341` tokens/rodada**) eleva a pilha de 6 servidores (232 ferramentas) para `118.672` (`>118.000`) tokens na Rodada 1 antes mesmo de inspecionar um único clipe.

---

## Análise Profunda da Arquitetura: O Multiplexador Recheado de Prosa

Ao contrário de servidores MCP CRUD granulares que registram um endpoint por operação, o `davinci-resolve` consolida centenas de chamadas da Resolve Scripting API em **37 multiplexadores de domínio** (`timeline`, `resolve_control`, `media_analysis`, `media_pool`, `timeline_item_color`, `fusion_comp`, `render`, `gallery_stills` e outros 29). Quase todas as ferramentas compartilham a mesma assinatura minimalista de dois campos:

```json
{
  "action": "<operation_name>",
  "params": { ... }
}
```

Como `params` é um invólucro `object | null` sem tipagem estrita, as propriedades do JSON Schema quase não carregam detalhes estruturais. Em vez disso, o autor do servidor embute todo o catálogo de ações, formatos de retorno, avisos de comportamento entre Resolve 19.x e 21.x e travas de segurança diretamente na string `description` de cada ferramenta.

### As 5 Ferramentas Mais Pesadas do `davinci-resolve`

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Papel e Causa Raiz do Inchaço |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `timeline` | **6.142** | **96** | **Docstring de 21.677 chars** cobrindo ~55+ ações de linha do tempo: adicionar/remover/travar faixas, `clip_where`, variantes não destrutivas (`create_variant_from_ranges` / `ripple_insert`), corte por transcrição (`get_transcript`, `propose_cuts`, `apply_cuts`), importação XML/AAF/FCPXML/DRP (`import_timeline_checked`), sondas de áudio Fairlight (`safe_set_audio_properties`) e alertas de taxa de quadros SMPTE. |
| 2 | `resolve_control` | **3.342** | **88** | Ciclo de vida do aplicativo (`launch(headless?)`, `runtime_mode`, `get_version`), polling de `job_status` em segundo plano, consultas de comportamento por versão `api_truth` e troca de páginas da interface. |
| 3 | `media_analysis` | **3.036** | **94** | Análise de mídia no escopo do projeto, limites de visão/transcrição (`get_caps`, `set_caps_preset`, `get_ai_governance`), jobs duráveis em fatias (`start_batch_job`, `run_batch_job_slice`), `commit_vision`, estratos de percepção (`strata_run`, `take_diff`, `cut_candidates`) e batidas narrativas (`plan_story_beats`). |
| 4 | `media_pool` | **2.605** | **94** | Hierarquia de pastas do Media Pool, criação multicâmera nativa do Resolve 21.1 (`create_multicam_clip`), `create_timeline_from_clips` (até 32 faixas), exclusão de pastas e invólucros protegidos `safe_*` / `*_checked`. |
| 5 | `timeline_item_color` | **2.242** | **98** | Correção de cor na página Color (`grade_evidence_base`, `safe_set_cdl`, `safe_copy_grade`, `safe_apply_drx`, `apply_trace_plan`, `safe_export_lut`), Magic Mask v2 HITL (`create_magic_mask`), grupos de cor e alertas de indexação (`NodeIndex` 1-based vs. `item_index` 0-based). |

*(A segunda faixa também permanece pesada: `fusion_comp` com `1.899` brutos / `88` minificado, `render` com `1.838` / `93`, `timeline_frame` com `1.649` / `99`, `timeline_item` com `1.623` / `98` e `media_pool_item` com `1.510` / `86`.)*

### O Paradoxo da Compactação Estática: Por que `39.780 → 3.411` Quebra a Usabilidade

Um esquema estático minificado reduz o `davinci-resolve` em **91,4%** (`39.780 → 3.411` tokens; `timeline` cai de `6.142` para `96` tokens). **Não confie cegamente nesse número.** Quando um processo minificado trunca strings `description` para ~120 chars, `timeline` vira `{action: string, params: object}` sem nenhuma lista de nomes válidos de `action`! O agente é forçado a adivinhar strings de ação ou queimar múltiplas rodadas sondando erros.

Em contraste, o dobramento preguiçoso BM25 (`hardfence mcp-diet`) mantém todas as 37 ferramentas atrás de um micronúcleo de **387 tokens** (`mcp_discover` + `mcp_invoke`). Quando o agente realmente precisa cortar uma linha do tempo, `mcp_discover` recupera o esquema completo e **não truncado** de `timeline` sob demanda — e o próprio servidor expõe `timeline(action="action_help", params={"name": "<action>"})` para ajuda detalhada de parâmetros e exemplos — mantendo custo inicial quase zero sem cegar o modelo.

---

## Decomposição de Custo em Duas Camadas e Falhas Reais no Resolve

### Camada 1: Inchaço Inicial de Esquemas e Colapsos do Prompt Cache de 5 Minutos

Mesmo com Prompt Caching da Anthropic ou OpenAI ativado, sessões interativas no DaVinci Resolve quebram a localidade de cache rotineiramente:

1. **Expiração de TTL durante renderizações no Deliver e jobs de IA:** Caches padrão de prefixo expiram após **5 minutos** de inatividade. Acompanhar uma exportação ProRes no Deliver, rodar `transcribe_audio` ou esperar `detect_scene_cuts` terminar ultrapassa facilmente 5 minutos — invalidando o prefixo em cache de `39.780` tokens (ou `99.331` tokens em múltiplos servidores) e disparando cobrança cheia de escrita de cache na sua próxima instrução simples.
2. **Reinicializações do host e alternâncias de modo headless:** Reiniciar o Resolve após um travamento ou alternar modos em `resolve_control` reinicializa a ponte; qualquer pequena variação no registro de ferramentas invalida o hash de prefixo.
3. **Criação de subagentes:** Disparar um subagente auxiliar para inspecionar transcrições ou presets de renderização repete a partida a frio de `39.780` tokens por subagente.

### Camada 2: Efeito Bola de Neve em `tools/call` e Peculiaridades da API do Resolve

Quando o agente começa a chamar ferramentas, os despejos de estado do Resolve e as limitações da API ampliam rapidamente o histórico da conversa:

- **Respostas inline em Base64 e DRX:** `gallery_stills.grab_and_export` documenta diretamente em seu esquema que dados de arquivo podem vir embutidos na resposta (`DRX` como texto e imagens como `base64`) e recusa execução com `PLAYBACK_ACTIVE` se o transporte estiver em reprodução.
- **Arrays pesados de timeline e transcrição:** `timeline.get_items`, `timeline.probe_timeline_structure`, `timeline.get_transcript` e `folder.get_clips` retornam grandes listas de limites de clipes, metadados de marcadores e transcrições palavra por palavra que são reenviadas em múltiplas rodadas subsequentes.
- **Peculiaridades silenciosas da API gerando loops de tentativa:** `timeline.safe_set_audio_properties` avisa que a Scripting API do Resolve ignora silenciosamente escritas de Volume, Pan e EQ (retornando `known_limitation`), enquanto `timeline.probe_timeline_structure` alerta que importar áudio WAV pode congelar a taxa de quadros de importação do projeto fora do fps da timeline, e `timeline_item_color.create_magic_mask` retorna `needs_hitl` exigindo cliques manuais na interface. Cada detalhe mal interpretado gera rodadas extras de depuração carregando todo o histórico pesado.

---

## Comparação Justa entre 6 Soluções para Redução de Tokens MCP

Nenhuma ferramenta isolada resolve todas as restrições entre pontes locais de edição não linear e fluxos SaaS remotos. Veja como as seis abordagens reais e documentadas se comparam:

| Solução | Alvo Principal | Transportes e Runtime | Impacto Medido / Relatado | Pontos Fortes | Compromissos Honestos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1 (`tools/list`) | API gerenciada / `mcp_toolset` (0 proxy local) | Redução inicial de **~85%** ([Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)) | Zero processos de proxy local; preserva limites do prefixo de prompt cache | Preso à Anthropic API e Claude Code (indisponível no Cursor, Codex CLI ou Antigravity); não comprime payloads da Camada 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Camada 1 + Camada 2 opcional (`--shrinkfit`) | `stdio`, `streamable-http`, `sse` + OAuth (Rust + Python/TS) | Redução de **70%–97%** nos esquemas; `--shrinkfit` limita respostas `>20.000` chars | Suporte nativo a HTTP/SSE/OAuth remotos; níveis `low`/`medium`/`high`/`max` + `--shrinkfit` recuperável | Depende de binários compilados Rust/PyO3/napi-rs; não inclui auditoria offline de faturamento nem perícia de colapso de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1 + Segurança | `stdio`, `streamable-http`, `sse` (daemon Go + Web UI) | Alta redução inicial via BM25; contorna limites de 40/128 ferramentas | Quarentena contra Tool Poisoning Attack (TPA) + varredura SARIF (Snyk/Semgrep/Trivy); agrega stdio + HTTP/SSE | Ciclo de vida de daemon, Web UI e aprovações de quarentena adicionam peso operacional para editores solo; sem compressão JSON sem perdas |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1 (Isolamento de Workspace) | `stdio`, `streamable-http`, `sse` (Node.js + Docker + BD) | Depende da granularidade manual dos Workspaces | Web GUI limpa com Workspaces isolados compatíveis com RBAC (ex.: Vídeo Resolve vs. Código) e controles por ferramenta | Pilha pesada com Docker/Node.js + banco de dados; não faz dobramento automático BM25 por rodada dentro de um workspace ativo; repositório indica atrasos de manutenção |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Camada 2** (`tools/call`) | Apenas `stdio` (Python `terse-mcp`) | **59,1%** em payloads da API do GitHub; **40%–80%+** em JSON verboso; **22,6%** em custos de resultado MCP | Serialização estrutural sem perdas (`__terse_dict__` + `__terse_table__`) preservando 100% dos campos de clipes/marcadores | **Não** dobra esquemas iniciais de `tools/list` (`39.780` tokens/rodada permanecem intactos salvo se empilhado sob um dobrador da Camada 1) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(autor)* | Camada 1 + limite `16KB` + Auditoria | Apenas `stdio` (Python puro `>=3.11` stdlib, 0 deps) | **99,0%** no Resolve (`39.780 → 387`); **99,6%** na pilha de 5 servidores (`99.331 → 387`) | 0 dependências externas e 0 chamadas de rede auditadas por AST; dobramento BM25 `<0.2ms` + perícia de cache `token-autopsy` | **Apenas `stdio`** (sem Web UI, Streamable HTTP ou OAuth); requer Python `>=3.11`; truncamento rígido em `16KB` (`16.384 B`) em vez de serialização sem perdas estilo Terse |

*Dica de engenharia:* Como `timeline.get_items` e `media_analysis` do `davinci-resolve` retornam arrays JSON densos e repetitivos, empilhar o **Terse abaixo de um dobrador da Camada 1** (`mcp-diet` ou `mcp-compressor`) permite pagar `387` tokens na partida enquanto mantém respostas extensas de linha do tempo compactas e sem perdas.

---

## Autoauditoria em 60 Segundos e Guia de Decisão por Cenário

### Meça sua Instalação do Resolve Offline em 60 Segundos

Com o DaVinci Resolve em execução local (para que a ponte MCP responda a `tools/list`), execute estes comandos somente leitura (`0` chamadas de rede externas):

```bash
# 1. Mede a sobrecarga inicial de tools/list por servidor e por ferramenta
uvx hardfence mcp-audit

# 2. Atribui o consumo dos últimos 7 dias (colapsos de cache vs. despejos na Camada 2)
uvx hardfence autopsy --days 7

# 3. Opcional: dobra servidores stdio locais no .mcp.json para 387 tokens/rodada
uvx hardfence mcp-diet enable --config .mcp.json
```

### Guia de Decisão

- **Apenas Claude Code / Anthropic API, sem middleware extra:** Ative `defer_loading: true` no `davinci-resolve` e nos servidores criativos secundários.
- **Resolve local + servidores remotos HTTP/OAuth em equipe:** Use **Atlassian Labs `mcp-compressor`** (com `--shrinkfit` ativo para consultas grandes de timeline).
- **Uso misto do Resolve com plugins MCP comunitários não confiáveis:** Use **`mcpproxy-go`** para dobramento BM25 com quarentena TPA.
- **Loops intensos de `timeline.get_items` / transcrições ao longo de 30+ rodadas:** Combine um dobrador da Camada 1 com **Terse**, ou solicite intervalos filtrados via `clip_where` em vez de despejos completos da linha do tempo.
- **Estação local multicliente (Cursor + Claude Code + Codex) precisando de dobramento `stdio` sem dependências + diagnóstico de colapso de cache:** Use **`hardfence` (`mcp-diet` + `token-autopsy`)**.

---

## Perguntas Frequentes (FAQ)

### 1. Por que o `davinci-resolve` consome 39.780 tokens (1.075 em média) com apenas 37 ferramentas?
Porque todas as 37 ferramentas são multiplexadores de ações (`{action, params}`) que empacotam ~55+ subcomandos, contratos de parâmetros, notas de versão e travas de segurança dentro de longas strings `description`. Somente `timeline` soma `21.677` chars (`6.142` tokens), e as 5 ferramentas principais concentram `17.367` dos `39.780` tokens brutos do servidor.

### 2. Se o esquema minificado reduz o `davinci-resolve` de `39.780 → 3.411` tokens (-91,4%), por que não usar apenas isso?
Porque o processo minificado apaga os blocos em prosa de `description` onde o `davinci-resolve` documenta os nomes válidos de `action` e as chaves de `params`. A descoberta preguiçosa via BM25 (`mcp_discover` ou `get_tool_schema`) mantém o custo inicial em `387` tokens e carrega a docstring completa e intacta de `timeline` ou `timeline_item_color` somente quando você realmente edita ou corrige cor.

### 3. Por que sessões no DaVinci Resolve continuam estourando limites de tokens mesmo com Prompt Caching ativado?
Renderizações longas no Deliver, lotes de `transcribe_audio` ou ajustes manuais na página Color ultrapassam rotineiramente o TTL de 5 minutos do Prompt Cache. Quando o cache expira — ou o Resolve reinicia e altera o estado das ferramentas — sua próxima instrução volta a pagar tarifa cheia de gravação de cache sobre `39.780` tokens (ou `99.331` tokens na pilha de 5 servidores).

### 4. O `hardfence mcp-diet` evita que exportações de quadros em base64 ou despejos de `get_transcript` inundem o contexto?
Sim, por meio de um teto rígido: o `mcp-diet` aplica uma barreira determinística de truncamento em `16KB` (`16.384 B`) com dicas de paginação em resultados gigantes de `tools/call`. Porém, se você precisa de retenção JSON 100% sem perdas para arrays médios de timeline (`16KB–50KB`), empilhe o **Terse** ou passe caminhos `folder_path` em vez de imagens base64 inline.

---

## Benchmarks Relacionados e Navegação

- **Tabela Mestra Principal:** [Benchmark de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- **Resumo da Categoria:** [Benchmark de Tokens MCP de Vídeo e Criação](../roundups/video-mcp-token-benchmark.md)
- **Benchmarks Similares de NLE e Criação:** [EditRoom MCP](../tools/editroom.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md)
- **Índice em Português:** [Índice de Benchmarks em Português](../index.md)
