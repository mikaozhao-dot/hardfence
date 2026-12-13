[English](../../en/roundups/video-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/video-mcp-token-benchmark.md) | [Índice](../index.md)

# Benchmark MCP de Vídeo, 3D e Criação (12 Servidores): 686 Ferramentas, 233.353 Tokens/Rodada e 6 Soluções Comparadas

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Conectar um agente de codificação por IA diretamente a um editor não linear (NLE), compositor de motion graphics, grafo de cena 3D ou gerador de IA baseado em nós via Model Context Protocol (MCP) transforma fluxos de automação criativa. Em vez de copiar e colar trechos de ExtendScript ou comandos no console Python manualmente, um agente no Claude Code, Cursor, Codex CLI ou Antigravity consegue inspecionar linhas do tempo, conformar clipes, ajustar nós de cor no DaVinci Resolve, disparar fluxos no ComfyUI, manipular cenas no Blender/Unity/Unreal e exportar entregas em um único ciclo.

Então você abre o painel de uso da sua API. Em uma estação real de produção de vídeo macOS executando cinco servidores MCP residentes, cada nova sessão consome **99.331 tokens de entrada na Rodada 1** (`193` ferramentas; reduzidos para `387` tokens/rodada via `hardfence mcp-diet`, `-99,6%`)—antes mesmo de você digitar `"oi"`. Somando a ponte local de ComfyUI (`comfy-mcp`, `39` ferramentas ≈ `19.341` tokens/rodada; telemetria ao vivo v0.10.0 em `17.510` tokens), a pilha completa de 6 servidores (`davinci-resolve`, `libtv`, `chrome-devtools`, `editroom`, `gbrain` e `comfy-mcp`) chega a **232 ferramentas e 118.672 tokens (>118.000 tokens/rodada)**. Expandindo para todos os **12 servidores MCP de Vídeo e Criação** auditados em nosso [Benchmark Mestre de 50 Servidores](./50-mcp-token-benchmark.md), o catálogo combinado abrange **686 ferramentas de origem** e **233.353 tokens brutos de esquema por rodada** (**123.668 tokens** mesmo após minificação JSON).

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com pontos fortes verificados, limitações reais e links oficiais. As próprias restrições do `hardfence`—transporte apenas `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido em `16KB`—são documentadas com igual transparência, e todas as medições locais podem ser reproduzidas offline via `uvx hardfence mcp-audit`.

---

## Metodologia e Fonte de dados

Todas as métricas de tokens deste comparativo são computadas deterministicamente com `estimate_tokens()` do `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`). Entre os 12 servidores MCP de Vídeo e Criação auditados aqui:

- **9 servidores (`Medição local em estação` / `local_measured`):** capturados diretamente via sondas `stdio` locais ao vivo (`mcp_probe.probe_server`) ou caches de esquema MCP da estação Antigravity (prefixos locais de sistema de arquivos omitidos).
- **3 servidores (`Extração de esquema de repositório público` / `public_repo_extracted`):** [`unity`](../tools/unity.md), [`unreal-engine`](../tools/unreal-engine.md) e [`jianying-capcut`](../tools/jianying-capcut.md)—extraídos diretamente de commits fixados de repositórios GitHub de origem.

---

## Linha de Base Real da Estação: 5 Servidores Residentes (99.331 → 387 Tokens/Rodada)

Na produção real, uma estação criativa raramente monta apenas uma ponte NLE. Ela roda em conjunto com um canvas generativo de storyboards, um auxiliar de linha do tempo, inspeção de navegador para checagens de publicação e uma base persistente de conhecimento do projeto:

| Servidor MCP | Fonte de dados | Papel no Pipeline Criativo | Ferramentas | Tokens Brutos / Rodada | Média / Ferr. | Minificados | Dobrado (`387`) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | Medição local em estação | Linha do tempo NLE, página Color, Media Pool, Deliver | 37 | 39.780 | 1.075 | 3.411 | 387 (-99,0%) |
| [`libtv`](../tools/libtv.md) | Medição local em estação | Canvas generativo de vídeo/imagem e storyboards | 70 | 38.413 | 549 | 23.787 | 387 (-99,0%) |
| [`chrome-devtools`](../tools/chrome-devtools.md) | Medição local em estação | Inspeção de navegador e verificação de publicação | 33 | 9.165 | 278 | 6.073 | 387 (-95,8%) |
| [`editroom`](../tools/editroom.md) | Medição local em estação | Montagem de cortes, legendas e auxiliares de áudio | 44 | 8.502 | 193 | 6.792 | 387 (-95,4%) |
| [`gbrain`](../tools/gbrain.md) | Medição local em estação | Base de conhecimento do projeto e memória de roteiros | 9 | 3.471 | 386 | 3.095 | 387 (-88,9%) |
| **Subtotal de 5 servidores residentes** | **Medição local em estação** | **Pilha padrão de produção** | **193** | **99.331** | **515** | **43.158** | **387 (-99,6%)** |
| *(Opcional)* [`comfy-mcp`](../tools/comfy-mcp.md) | Medição local em estação | Execução local de fluxos de nós ComfyUI | +39 | ≈ +19.341 | 496 | +3.909 | Incluído em 387 |
| **Total expandido de 6 servidores** | **Medição local em estação** | **Pilha completa local de NLE + geração por nós ComfyUI** | **232** | **118.672 (>118k)** | **512** | **47.067** | **387 (-99,7%)** |

*(Nota de telemetria sobre [`comfy-mcp`](../tools/comfy-mcp.md): a linha de base canônica é `39` ferramentas ≈ `19.341` tok/rodada; uma sonda `stdio` ao vivo contra o `comfy_mcp` v0.10.0 local registra `39` ferramentas = `17.510` tokens brutos.)*

---

## Benchmark Completo dos 12 Servidores MCP de Vídeo e Criação

Expandindo dessa estação de 5 servidores para todos os **12 servidores MCP de Vídeo, NLE, 3D, Game Engine e Design**, o conjunto atinge **686 ferramentas** e **233.353 tokens brutos/rodada**:

| Posição | Servidor (`slug`) | Fonte de dados | Ferramentas | Tokens Brutos | Média / Ferr. | Minificados | Dobrado | Redução | Ferramentas Mais Pesadas (Tokens Brutos) e Ressalvas |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`davinci-resolve`](../tools/davinci-resolve.md) | Medição local em estação | 37 | 39.780 | 1.075 | 3.411 | 387 | 99,0% | `timeline` (6.142); `resolve_control` (3.342); `media_analysis` (3.036) |
| 2 | [`libtv`](../tools/libtv.md) | Medição local em estação | 70 | 38.413 | 549 | 23.787 | 387 | 99,0% | `ask_followup_questions` (2.049); `export_video` (1.994); `update_node` (1.740) |
| 3 | [`premiere-pro`](../tools/premiere-pro.md) | Medição local em estação | 283 | 38.042 | 134 | 29.280 | 387 | 99,0% | `build_brand_spot_from_mogrt_and_assets` (1.272); `assemble_product_spot` (1.140). *`PREMIERE_MCP_TOOLSET=full` (283) vs modo padrão de busca de 5 ferramentas (839 tok brutos).* |
| 4 | [`unity`](../tools/unity.md) | Extração de esquema de repositório público | 50 | 32.856 | 657 | 22.309 | 387 | 98,8% | `manage_physics` (2.332); `manage_ui` (2.081); `manage_graphics` (1.928) |
| 5 | [`after-effects`](../tools/after-effects.md) | Medição local em estação | 57 | 22.250 | 390 | 16.355 | 387 | 98,3% | `animate-to-audio` (1.634); `animate-from-data` (1.592); `populate-template` (1.355). *Medido `a-y-ibrahim/after-effects-mcp@1.13.0` (57 ferramentas); `Dakkshin/after-effects-mcp` registra 13 ferramentas.* |
| 6 | [`comfy-mcp`](../tools/comfy-mcp.md) | Medição local em estação | 39 | 19.341 | 496 | 3.909 | 387 | 98,0% | `search_templates` (867); `nodes` (770); `set_workflow_slot` (719). *Canônico 19.341 tok; sonda ao vivo v0.10.0 17.510 tok.* |
| 7 | [`unreal-engine`](../tools/unreal-engine.md) | Extração de esquema de repositório público | 43 | 11.588 | 269 | 6.193 | 387 | 96,7% | `set_blueprint_variable_properties` (1.888); `add_node` (1.277); `set_node_property` (1.209) |
| 8 | [`final-cut-pro`](../tools/final-cut-pro.md) | Medição local em estação | 15 | 9.171 | 611 | 6.762 | 387 | 95,8% | `edit` (4.798); `inspect` (587); `gen` (386) |
| 9 | [`editroom`](../tools/editroom.md) | Medição local em estação | 44 | 8.502 | 193 | 6.792 | 387 | 95,4% | `set_transform` (1.109); `set_effects` (727); `export` (520) |
| 10 | [`jianying-capcut`](../tools/jianying-capcut.md) | Extração de esquema de repositório público | 20 | 6.718 | 336 | 2.347 | 387 | 94,2% | `add_text_segment` (1.434); `add_video_segment` (937); `add_video_keyframe` (522) |
| 11 | [`blender`](../tools/blender.md) | Medição local em estação | 26 | 5.551 | 214 | 1.982 | 387 | 93,0% | `get_python_api_docs` (806); `search_manual_docs` (481); `search_api_docs` (480) |
| 12 | [`figma`](../tools/figma.md) | Medição local em estação | 2 | 1.141 | 570 | 541 | 387 | 66,1% | `download_figma_images` (803); `get_figma_data` (338) |
| **—** | **Total (12 Servidores)** | **9 Locais / 3 Repo** | **686** | **233.353** | **340** | **123.668** | **387 / proxy** | **—** | **Os 3 maiores (`davinci-resolve`, `libtv`, `premiere-pro`) = 116.235 tok (49,8%)** |

### Quatro Padrões Arquiteturais Revelados pelos Dados Criativos

1. **Megaferramentas monolíticas se escondem em servidores de poucas ferramentas:** [`final-cut-pro`](../tools/final-cut-pro.md) expõe apenas 15 ferramentas, mas sua única ferramenta `edit` consome **4.798 tokens** (`52,3%` de todo o orçamento do servidor). Da mesma forma, no [`davinci-resolve`](../tools/davinci-resolve.md) (`37` ferramentas, `39.780` tok/rodada), a ferramenta mais pesada `timeline` pesa **6.142 tokens**—a definição individual mais pesada entre todos os 50 servidores auditados—impulsionada por longos avisos SMPTE e documentação aninhada de subcomandos (minificada para `96` tokens com `minify_tool_schema()`).
2. **Divergência entre conjunto completo e fachada de busca:** [`premiere-pro`](../tools/premiere-pro.md) (`hetpatel-11/Adobe_Premiere_Pro_MCP`) explode para **283 ferramentas (`38.042` tokens)** no modo `PREMIERE_MCP_TOOLSET=full`—7× o limite de 40 ferramentas do Cursor—enquanto sua fachada padrão de busca expõe 5 meta-ferramentas (`839` tokens). [`after-effects`](../tools/after-effects.md) mostra divisão paralela entre o pacote npm completo `after-effects-mcp@1.13.0` (`57` ferramentas, `22.250` tokens) e o servidor enxuto `Dakkshin/after-effects-mcp` de 13 ferramentas.
3. **Pontes de motores replicam inspetores de editor em JSON:** [`unity`](../tools/unity.md) (`32.856` tokens) e [`unreal-engine`](../tools/unreal-engine.md) (`11.588` tokens) expõem esquemas de física, UI, gráficos, câmera e propriedades Blueprint que resistem à minificação (`unity` retém `22.309` tokens mesmo após remover textos descritivos).
4. **Mesmo pontes leves pertencem a uma pilha multiplexada:** [`figma`](../tools/figma.md) (`2` ferramentas, `1.141` tokens) e [`blender`](../tools/blender.md) (`26` ferramentas, `5.551` tokens) parecem modestos sozinhos, mas ao conectar Resolve + LibTV + EditRoom + Blender + Figma juntos, a sobrecarga bruta na Rodada 1 ultrapassa `93.000+` tokens se não for dobrada atrás de um único microkernel de descoberta.

---

## Por Que Contas de MCP de Vídeo e Criação Explodem: Camada 1 vs. Camada 2

### Camada 1: Imposto Inicial de Esquema e Penhascos de Expiração de Cache

Clientes MCP padrão injetam toda a matriz `tools/list` no prefixo de sistema. Equipes frequentemente presumem que o **Prompt Caching** neutraliza esse imposto, mas pipelines de vídeo e 3D invalidam caches continuamente:

- **Expirações de TTL de 5 minutos durante renderizações e previews em RAM:** Parar 6 minutos para acompanhar uma exportação ProRes no DaVinci Resolve, inspecionar escopos de cor ou aguardar um sampler do ComfyUI ou render Cycles no Blender expira o *prompt cache*—transformando o próximo prompt de uma linha em outra escrita completa sem cache de **99.331 tokens** (da pilha de 5 servidores residentes).
- **Subagentes paralelos e reinícios do host:** Iniciar um subagente de revisão ou reiniciar uma ponte NLE paga novamente a taxa fria de entrada em cada esquema de origem.
- **Diluição de atenção e tetos de cliente:** Montar `premiere-pro` (`283` ferramentas) ou `libtv` (`70` ferramentas) rompe o teto de 40 ferramentas do Cursor e dilui a seleção de ferramentas entre dezenas de parâmetros ociosos de animação ou física.

### Camada 2: Bola de Neve de Respostas em Execução (`tools/call`)

Assim que a edição começa, a **Camada 2** multiplica a fatura. Linhas do tempo de vídeo e grafos de cena 3D são matrizes de objetos profundamente aninhadas:
- Chamar ferramentas de inspeção de linha do tempo devolve centenas de estruturas de clipes com caminhos de origem, deslocamentos de quadros, índices de trilha e metadados de transição.
- Inspecionar uma composição do After Effects despeja árvores de camadas, matrizes de transformação, expressões e listas de *keyframes*.
- Listar hierarquias de cena Unity/Unreal ou grafos de nós ComfyUI acrescenta dezenas de kilobytes de chaves JSON repetitivas que são **retransmitidas em cada rodada seguinte** até a compactação rodar.

---

## Comparação de 6 Ferramentas de Redução de Tokens MCP

| Solução | Alvo Principal | Suporte a Clientes | Economia Verificada | Execução e Configuração | Limitações Honestas |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas Claude API e Claude Code | **~85%** inicial ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Nativo (`defer_loading: true`), 0 processos extras (Proprietário) | Preso à Claude API e ao Claude Code; não transfere para Cursor, Codex CLI ou Antigravity; sem compressão de respostas na Camada 2. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas + `--shrinkfit` opcional | Qualquer cliente MCP (`stdio`, `streamable-http`, `sse`, OAuth) | **70%–97%** de redução inicial no esquema | Núcleo Rust compilado + Python (`mcp-compressor==0.40.3`) / bindings TS (Apache-2.0) | Depende de binários nativos Rust/PyO3/napi-rs; sem autópsia offline de sessões não-MCP ou forense de colapso de cache. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP (`stdio`, HTTP/SSE) | Alta redução inicial via BM25; contorna tetos 40/128 | Daemon Go compilado + Web UI + bandeja macOS (MIT) | Daemon + aprovação de quarentena TPA adicionam peso operacional para estações criativas individuais; sem compressão JSON sem perdas na Camada 2. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Workspaces | Qualquer cliente MCP (`stdio`, HTTP/SSE) | Depende da divisão manual de *workspaces* | Docker Compose + Node.js + DB + Web GUI (MIT) | Ferramentas dentro de um *workspace* ativo `"Video Production"` ainda carregam por completo salvo se pareadas com busca preguiçosa; README cita atrasos de manutenção. |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | Qualquer cliente MCP `stdio` | **59,1%** em cargas GitHub; **40%–80%+** em JSON prolixo; **22,6%** no custo MCP (0,71% na fatura completa) | Proxy transparente Python `terse-mcp==0.52.2` via `__terse_dict__` + `__terse_table__` sem perdas (MIT) | Não dobra esquemas `tools/list` (a linha de base de 99.331 tokens fica intacta sozinha); adiciona guia inicial de formato; exige empilhamento com compactador de Camada 1. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `16KB` + Auditoria | Qualquer cliente MCP `stdio` | **99,6%** na pilha de 5 servidores (`99.331 → 387`); **98,62%** na demo de 93 ferramentas | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` tok/rodada) + `token-autopsy`; Python `>=3.11` stdlib puro, 0 deps, zero rede por AST (MIT; PyPI `hardfence v1.1.3`) | Apenas `stdio` hoje (sem Web GUI, sem proxy remoto HTTP/OAuth); requer Python `>=3.11`; truncamento rígido em `16KB` (`16.384 B`) em vez de recodificação JSON sem perdas. |

Referências de documentação: [Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor`](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go`](https://docs.mcpproxy.app/) · [MetaMCP](https://docs.metamcp.com) · [Repositório Terse](https://github.com/inth3shadows/terse) · [Repositório `hardfence`](https://github.com/mikaozhao-dot/hardfence).

---

## Auditoria CLI em 60 Segundos e Matriz de Decisão

Meça sua estação criativa offline com zero chamadas de rede antes de alterar configurações:

```bash
# Inspecionar a sobrecarga de esquema na Rodada 1 por servidor NLE/3D/AIGC
uvx hardfence mcp-audit

# Atribuir 7 dias de gasto histórico de sessão (colapsos de cache vs despejos de linha do tempo na Camada 2)
uvx hardfence autopsy --days 7
```

- **Use Anthropic Tool Search (`defer_loading: true`)** se você permanece 100% dentro do Claude Code / Anthropic Messages API e quer zero processos locais.
- **Use Atlassian Labs `mcp-compressor`** se você integra ferramentas NLE locais `stdio` com gateways criativos remotos Streamable HTTP / OAuth entre múltiplos IDEs.
- **Use `mcpproxy-go`** se você instala MCPs criativos comunitários não auditados e precisa de descoberta BM25 com quarentena contra *Tool Poisoning Attack* (TPA).
- **Use MetaMCP** se você deseja uma Web UI visual para separar *workspaces* de `"Video Editing"` e `"Backend Coding"`.
- **Adicione Terse** abaixo de um compactador de Camada 1 quando edições longas retornarem matrizes JSON de vários kilobytes de clipes, keyframes ou objetos de cena entre `16KB–50KB` que você não pode truncar.
- **Use `hardfence` (`mcp-diet` + `token-autopsy`)** se você executa uma pilha criativa local `stdio` (`davinci-resolve`, `libtv`, `comfy-mcp`, `editroom`, `premiere-pro`, `blender`) e quer um proxy Python stdlib sem dependências reduzindo `99.331 → 387` tokens/rodada além de diagnóstico offline de colapso de cache.

---

## Perguntas Frequentes (FAQ)

### 1. Por que servidores MCP de DaVinci Resolve, Premiere Pro e After Effects consomem tantos tokens?
Servidores de vídeo e 3D expõem superfícies de API extensas (`37–283` ferramentas) com JSON Schemas profundamente aninhados para códigos de tempo SMPTE, índices de trilha, parâmetros de cor LUT/CDL, keyframes e codecs de renderização. Ferramentas monolíticas individuais como `timeline` (`6.142` tokens) no [`davinci-resolve`](../tools/davinci-resolve.md) (`37` ferramentas, `39.780` tok/rodada) e `edit` (`4.798` tokens) no [`final-cut-pro`](../tools/final-cut-pro.md) carregam milhares de tokens de instruções de segurança e valores enum logo na Rodada 1.

### 2. Por que `premiere-pro` chegou a 283 ferramentas quando o README cita 5 ferramentas?
`hetpatel-11/Adobe_Premiere_Pro_MCP` oferece dois modos: uma fachada padrão de busca expondo `5` meta-ferramentas (`839` tokens brutos) e `PREMIERE_MCP_TOOLSET=full` expondo todas as **283 ferramentas concretas (`38.042` tokens)**. Sempre verifique qual modo o seu `.mcp.json` passa antes de presumir baixa sobrecarga de esquema.

### 3. O Prompt Caching elimina o custo de 99.331 tokens da estação?
Não. Aguardar 6 minutos por uma exportação no Resolve, um sampler do ComfyUI ou um render Cycles ultrapassa o TTL padrão de 5 minutos do cache, forçando uma nova escrita completa sem cache no próximo prompt. Subagentes paralelos e reinícios do host disparam a mesma penalidade fria.

### 4. Posso combinar `hardfence mcp-diet` com `Terse` em MCPs de vídeo?
Sim, quando necessário para a Camada 2. O `mcp-diet` elimina o inchaço de esquema na Camada 1 (`99.331 → 387` tokens/rodada) e limita respostas descontroladas em `16KB` (`16.384 B`) com dicas de paginação, enquanto o `Terse` comprime sem perdas matrizes JSON repetitivas de objetos (`40%–80%+`) dentro das cargas `tools/call`.

### 5. Onde posso inspecionar as análises individuais e os dados completos de todos os 50 servidores?
Siga os links individuais na tabela acima—como [`davinci-resolve`](../tools/davinci-resolve.md), [`libtv`](../tools/libtv.md), [`premiere-pro`](../tools/premiere-pro.md), [`unity`](../tools/unity.md) e [`comfy-mcp`](../tools/comfy-mcp.md)—ou explore o [Benchmark Mestre de 50 Servidores](./50-mcp-token-benchmark.md), o [Benchmark MCP de Desenvolvimento e Nuvem](./dev-cloud-mcp-token-benchmark.md), o [Benchmark MCP de Dados e Escritório](./data-office-mcp-token-benchmark.md) e o [Índice de Benchmarks](../index.md).
