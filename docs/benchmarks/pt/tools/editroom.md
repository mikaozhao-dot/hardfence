[English](../../en/tools/editroom.md) | [简体中文](../../zh-CN/tools/editroom.md) | [Benchmark de 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Resumo Vídeo e Criação](../roundups/video-mcp-token-benchmark.md) | [Índice](../index.md)

# Benchmark de Tokens do EditRoom MCP: 44 Ferramentas, Proliferação de Parâmetros Planos e Dobramento de 95,4%

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo são avaliadas de forma justa com seus pontos fortes reais, compromissos e links de repositório; as limitações do próprio `hardfence` (apenas `stdio`, exigência de Python `>=3.11`, ausência de Web UI ou proxy HTTP/OAuth e truncamento rígido em `16KB` em vez de recodificação JSON sem perdas) são declaradas explicitamente, e todas as medições locais podem ser reproduzidas offline via `uvx hardfence mcp-audit`.

À primeira vista, o **EditRoom MCP** parece enganosamente leve comparado a pontes monolíticas de pós-produção como o DaVinci Resolve MCP. Suas descrições têm média de apenas 167 chars, e suas definições na estação não carregam nenhum ruído de metadados `$schema`, `title`, `outputSchema` ou `annotations`. Ainda assim, sondar o EditRoom localmente mostra que suas **44 ferramentas consomem 8.502 tokens por rodada** — e o esquema estático minificado reduz apenas **20,1%** (`8.502 → 6.792` tokens).

Por que um servidor de edição não linear tão conciso resiste ao corte estático de descrições? O EditRoom distribui sua superfície de edição por 44 endpoints dedicados com listas amplas e planas de parâmetros (somente `set_transform` empacota 24 propriedades) e roda lado a lado com servidores criativos mais pesados na produção diária. Entender essa pegada — somada aos despejos na Camada 2 de linha do tempo e grades de quadros — explica por que o dobramento preguiçoso BM25 supera a remoção de prosa em esquemas planos de NLE.

---

## Origem da Medição e Métricas Principais

| Métrica | Valor | Observações |
| :--- | :--- | :--- |
| **Fonte de dados** | **Medição local em estação** (`local_measured`) | Sondado diretamente das definições MCP locais da estação |
| **Referência de evidência** | Cache MCP local da estação Antigravity (`~/.gemini/antigravity/mcp/editroom/*.json`, 44 definições em cache) | Fórmula: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Ferramentas expostas** | **44** | Biblioteca de mídia, timeline, transformações/efeitos/cor/legendas, exportação |
| **Custo bruto de esquema (Camada 1)** | **8.502 tokens/rodada** | Injetado no prefixo do sistema em todas as rodadas |
| **Média de tokens por ferramenta** | **193 tokens** | Média moderada por ferramenta, multiplicada pela proliferação de 44 ferramentas |
| **Esquema estático minificado** | **8.502 → 6.792 tokens/rodada** (`-20,1%`) | Versão minificada economiza apenas `1.710` tokens |
| **Custo dobrado (`hardfence mcp-diet`)** | **387 tokens/rodada** (`-95,4%`) | Micronúcleo fixo `mcp_discover` + `mcp_invoke` |
| **Rótulos de diagnóstico de inchaço** | `Verbose prose`, `Deep schemas`, `Tool sprawl` | Impulsionado por superfícies amplas de parâmetros e 44 ferramentas |

### Contexto Multi-Servidor da Estação (A Linha de Base Residente de 5 Servidores)

O EditRoom raramente roda isolado. Em nossa estação macOS diária de vídeo, ele integra uma pilha residente de 5 servidores:

| Servidor MCP | Papel na Pilha | Ferramentas | Tokens Brutos / Rodada | Média por Ferramenta |
| :--- | :--- | ---: | ---: | ---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | Timeline do DaVinci Resolve, Color, Media Pool, Deliver | 37 | 39.780 | 1.075 |
| `libtv` | Storyboard generativo, canvas de nós, vídeo/imagem assíncronos | 70 | 38.413 | 549 |
| `chrome-devtools` | Inspeção de navegador, depuração DOM/CSS, publicação | 33 | 9.165 | 278 |
| **`editroom`** | **Montagem NLE rápida, legendas, áudio, exportação** | **44** | **8.502** | **193** |
| `gbrain` | Base de conhecimento persistente e memória de roteiros | 9 | 3.471 | 386 |
| **Total Residente de 5 Servidores** | **Linha de base diária padrão da estação** | **193** | **99.331** | **515** |
| **Dobrado (`hardfence mcp-diet`)** | **Micronúcleo de 2 ferramentas nos 5 servidores** | **2** | **387** | **-99,6%** |

Adicionar o `comfy-mcp` local (**39 ferramentas ≈ `19.341` tokens/rodada** na linha de base bloqueada; a sonda ao vivo `comfy_mcp` v0.10.0 mede `17.510` tokens brutos) leva a pilha criativa de 6 servidores para **232 ferramentas** e **`118.672` tokens/rodada (`>118.000`)** antes mesmo do início da Rodada 1.

---

## Análise da Arquitetura: 44 Ferramentas e por que o Esquema Minificado Corta Apenas 20,1%

O EditRoom particiona suas 44 ferramentas em quatro grupos funcionais:

1. **Biblioteca de Mídia, Busca e Inspeção por IA (8):** `import_media`, `download_media`, `list_media`, `analyze_media`, `look_at_media`, `note_media`, `search_media`, `get_transcript`.
2. **Operações de Timeline e Clipes (13):** `add_clip`, `add_solid`, `add_title`, `add_track`, `delete_clips`, `detach_audio`, `duplicate_clip`, `freeze_frame`, `move_clip`, `reverse_clip`, `split_clip`, `trim_clip`, `auto_edit`.
3. **Transformação, Efeitos, Cor, Áudio e Legendas (12):** `list_looks`, `set_audio`, `set_captions`, `set_effects`, `set_grade`, `set_solid_color`, `set_speed`, `set_speed_ramp`, `set_title_style`, `set_transform`, `set_transition`, `set_track`.
4. **Projeto, Sequência, Marcadores, Reprodução e Exportação (11):** `get_project`, `save_project`, `history`, `set_sequence`, `set_in_out`, `set_marker`, `delete_markers`, `playback`, `get_frame`, `export`, `export_status`.

Diferentemente do [`davinci-resolve`](../tools/davinci-resolve.md) — que canaliza 55+ ações por multiplexadores `{action, params}` e embute manuais de 21.000 chars em descrições — o EditRoom atribui a cada ação um endpoint dedicado com argumentos planos. Isso cria um **piso rígido de redução estática**: não há metadados Pydantic (`title`, `outputSchema`, `annotations`) para remover, e listas amplas de parâmetros (`set_transform` 24 props, `set_title_style` 16 props, `export` 12 props, `set_grade` 12 props) não podem ser encurtadas sem quebrar o esquema.

### As 5 Ferramentas Mais Pesadas em Tokens no EditRoom MCP

| Posição | Nome da Ferramenta | Bruto | Minificado | Queda | Estrutura de Esquema e Parâmetros |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `set_transform` | **1.109** | **862** | -22,3% | **24 propriedades planas** (`clip_id`, `focus_x/y`, `from_focus_x/y`, `reset`, `scale`, `x/x_from/x_move/x_seconds/x_smooth/x_start`, `y/y_from/y_move/y_seconds/y_smooth/y_start`, `zoom/zoom_from/zoom_seconds/zoom_smooth/zoom_start`) + 3 enums (`["in","in_out","out","off"]`) |
| 2 | `set_effects` | **727** | **251** | -65,5% | **6 propriedades** (`clip_id` + 5 blocos `object` sem subtipos: `green_screen`, `hue_saturation`, `levels`, `mask`, `voice_isolation`); subchaves e intervalos vivem na prosa (`desc_len=931`) |
| 3 | `export` | **520** | **408** | -21,5% | **12 propriedades** (`codec`, `format`, `height`, `include_audio`, `loudness`, `name`, `quality`, `range_only`, `reframe_x/y`, `shape`, `wait`) + 4 enums + `-14/-16/-23` LUFS / `-1 dBTP` |
| 4 | `set_captions` | **508** | **315** | -38,0% | **7 propriedades** (`clip_ids`, `edit`, `hidden`, `highlight`, `position`, `remove`, `size`); `edit` é um array de objetos `{at, text}` (profundidade `3`) |
| 5 | `set_title_style` | **488** | **465** | -4,7% | **16 propriedades** (`bold`, `clip_id`, `color`, `font`, `outline*`, `shadow*`, `size`, `text`, `x`, `y`), `desc_len=58` — esqueleto puro de parâmetros |

Repare na armadilha de `set_effects`: o esquema minificado cai de `727 → 251` tokens *apenas* ao apagar a prosa que define as chaves aninhadas (`green_screen.threshold`, `levels.midtones`, `mask.corners`, `voice_isolation.amount`), deixando stubs `object` sem tipagem. A descoberta preguiçosa (`mcp_discover`) mantém todas as 44 ferramentas dobradas em **387 tokens (`-95,4%`)** e devolve o esquema não truncado de `set_effects` ou `set_transform` somente quando necessário.

---

## Análise de Custo em Duas Camadas: Penhascos de Cache na Camada 1 vs. Payloads de Mídia na Camada 2

### Camada 1: Imposto Inicial de `tools/list` e Dinâmica de Colapso de Cache
Isolado, o custo de `8.502` tokens/rodada do EditRoom é moderado, mas na pilha de 5 servidores ele ajuda a sustentar um piso de `99.331` tokens na Rodada 1. Enquanto isso, `export(wait=true)` pode bloquear por até ~4 minutos enquanto `analyze_media`, `get_transcript` e `voice_isolation` rodam processamento em segundo plano no Mac. Qualquer pausa de revisão maior que **5 minutos** expira os prefixos do Prompt Cache — transformando o próximo ajuste simples em cobrança cheia sem cache ou gravação de cache.

### Camada 2: Efeito Bola de Neve de `tools/call` no EditRoom
Quando a edição começa, cinco ferramentas do EditRoom inflam o histórico da conversa:
- **`get_project`:** Despeja toda a especificação da sequência, todas as faixas e **cada clipe** (`id`, `track`, `times`, `source`, `grade`, `sound`, `transition`). Verificações repetidas em edições multipista reenviam milhares de tokens JSON em múltiplas rodadas.
- **`get_transcript(words=true)`:** Emite **cada palavra falada com timestamps de início/fim** para todo o arquivo. Manter `words=false` (nível de sentença/pausa) ou filtrar primeiro com `search_media` economiza muito.
- **`list_media`:** Retorna todos os ativos da biblioteca (`id`, `name`, `kind`, `folder`, `length`, `size`, `fps`, `what it shows`, `whether people talk`, `notes` salvos).
- **`look_at_media` e `get_frame`:** `look_at_media` devolve até **12 quadros** em grade; `get_frame` devolve uma imagem de 640px na agulha de reprodução, inflando o histórico multimodal.
- **`set_captions` e `analyze_media`:** Retornam arrays completos de legendas ou listas pontuadas de momentos e batidas musicais.

---

## Comparação Justa: 6 Soluções para Redução de Tokens MCP

| Solução | Camada e Transporte | Economia Verificada / Relatada | Pontos Fortes | Compromissos Honestos |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1 (`managed-api`, `mcp_toolset`) | **~85%** de redução inicial (Anthropic Engineering) | Zero proxies locais; preserva fronteiras de prompt cache; melhora precisão de seleção | Preso à Anthropic API e Claude Code (não disponível em Cursor/Codex/Antigravity); transmite definição completa para indexação; sem teto na Camada 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | Camada 1 (`stdio`, `streamable-http`, `sse` + OAuth) | **70%–97%** iniciais; `--shrinkfit` opcional (>20k chars) | Núcleo Rust (`Apache-2.0`) + bindings Python/TS; suporta HTTP/SSE/OAuth; `--shrinkfit` recuperável | Requer binários nativos Rust/PyO3/napi-rs; sem auditoria offline de faturamento nem perícia de colapso de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1 + Segurança (`stdio`, `streamable-http`, `sse`) | Alta redução top-K via BM25 (contorna tetos de 40/128) | Binário Go + Web UI; quarentena TPA e varredura SARIF | Ciclo de vida do daemon e aprovações adicionam sobrecarga na edição solo; sem compressão JSON sem perdas na Camada 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Isolamento Camada 1 (`stdio`, `streamable-http`, `sse`) | Depende da granularidade dos workspaces | Web GUI Docker/Node.js com Workspaces isolados e controles por ferramenta | Requer Docker + BD; sem dobramento automático BM25 por rodada dentro de um workspace ativo; atrasos de manutenção upstream |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | Camada 2 (`stdio`, Python) | **59,1%** payloads GitHub; **40%–80%+** JSON; **22,6%** custo de resultado MCP | Serialização estrutural sem perdas (`__terse_dict__`, `__terse_table__`); empilha sob dobradores da Camada 1 | **Sem dobramento `tools/list` na Camada 1**; sobrecarga inicial única de formato; requer dobrador da Camada 1 para economia na Rodada 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(autor)* | Camada 1 + Limite `16KB` + Auditoria (`stdio`, Python `>=3.11`) | **95,4%** EditRoom (`44` ferramentas, `8.502 → 387`); **99,6%** 5 servidores (`99.331 → 387`) | Python puro stdlib (0 deps, 0 rede auditado por AST); dobramento BM25 `<0.2ms`; `mcp-audit` e `token-autopsy` offline | **Apenas `stdio`** (sem Web UI, HTTP ou OAuth); Python `>=3.11`; truncamento rígido em `16KB` (`16.384 B`) em vez de compactação sem perdas estilo Terse |

---

## Matriz de Decisão por Cenário e Auditoria CLI em 60 Segundos

| Cenário | Melhor Escolha | Justificativa |
| :--- | :--- | :--- |
| **Apenas Claude Code / Anthropic API** | **Anthropic Tool Search (`defer_loading`)** | Economia nativa de ~85% sem proxies |
| **Multicliente (Cursor + Claude + Codex), zero deps** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Reduz EditRoom (`44` ferramentas, `8.502 → 387`, `-95,4%`) e pilha de 5 servidores `99.331 → 387` (`-99,6%`) offline |
| **Misturando EditRoom local com MCPs HTTP/OAuth remotos** | **Atlassian Labs `mcp-compressor`** | Suporta Streamable HTTP, SSE, OAuth e `--shrinkfit` |
| **Plugins criativos de terceiros não confiáveis** | **`mcpproxy-go`** | Carregamento preguiçoso BM25 com quarentena TPA e checagens SARIF |
| **Reenvio intenso de JSON de `get_project` / `get_transcript`** | **Dobrador Camada 1 + `Terse`** | Dobra esquemas para ~387 tokens enquanto comprime JSON da Camada 2 em 40–80%+ |

Execute estes três comandos offline (zero chamadas de rede) para medir sua pilha local e ativar o dobramento:

```bash
# 1. Audita o custo inicial de tools/list por servidor
uvx hardfence mcp-audit

# 2. Analisa os últimos 7 dias de sessões
uvx hardfence autopsy --days 7

# 3. Dobra servidores stdio locais no .mcp.json para 387 tokens/rodada
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## Perguntas Frequentes (FAQ)

### 1. Por que o esquema estático minificado reduz o EditRoom MCP em apenas 20,1%?
O EditRoom já omite ruído de metadados (`$schema`, `title`, `outputSchema`, `annotations`) e usa descrições concisas (média `167,1` chars). A maior parte de seus `8.502` tokens está em superfícies amplas de propriedades planas (`set_transform` 24 props / `862` minificado; `set_title_style` 16 props / `465` minificado). Apenas o dobramento preguiçoso BM25 (`8.502 → 387`, `-95,4%`) elimina esquemas ociosos da Rodada 1.

### 2. O `hardfence mcp-diet` descarta subparâmetros de `set_effects` ao dobrar?
Não. O esquema minificado reduz `set_effects` (`727 → 251`) apagando a prosa que documenta as chaves aninhadas dentro de `green_screen`, `hue_saturation`, `levels`, `mask` e `voice_isolation`. O `mcp_discover` do `mcp-diet` devolve o esquema completo sob demanda ao editar efeitos.

### 3. Quais chamadas do EditRoom causam os maiores picos de tokens na Camada 2?
`get_project` (array completo de clipes/faixas), `get_transcript(words=true)` (timestamp de cada palavra), `list_media` (todos os ativos e notas), `look_at_media` (até 12 quadros) e `get_frame` (PNG de 640px). Manter `words=false` e usar `search_media` reduz drasticamente o histórico.

### 4. Quanto o EditRoom adiciona a uma estação de vídeo multi-servidor?
Sozinho ele custa `8.502` tokens (`44` ferramentas, `193` em média). Dentro da linha de base de 5 servidores junto a `davinci-resolve` (`39.780`), `libtv` (`38.413`), `chrome-devtools` (`9.165`) e `gbrain` (`3.471`), a carga inicial atinge **193 ferramentas = 99.331 tokens/rodada**, dobrada para **387 tokens/rodada (-99,6%)**.

### 5. Posso empilhar o `Terse` com o `hardfence mcp-diet` no EditRoom?
Sim. O `mcp-diet` dobra a Camada 1 (`tools/list`), enquanto o `Terse` compacta sem perdas arrays JSON da Camada 2 (`tools/call`) na faixa de `16KB–50KB`, cortando tanto a taxa inicial de esquema quanto o inchaço de reenvio no meio da sessão.

---

## Benchmarks Relacionados e Navegação
- [Benchmark Mestre de Consumo de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Resumo de Benchmarks MCP de Vídeo e Criação](../roundups/video-mcp-token-benchmark.md)
- [Benchmark de Tokens do DaVinci Resolve MCP](../tools/davinci-resolve.md)
- [Benchmark de Tokens do Jianying / CapCut MCP](../tools/jianying-capcut.md)
- [Benchmark de Tokens do Final Cut Pro MCP](../tools/final-cut-pro.md)
- [Índice de Benchmarks em Português](../index.md)
