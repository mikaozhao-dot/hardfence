[English](../../en/tools/premiere-pro.md) | [简体中文](../../zh-CN/tools/premiere-pro.md) | [Resumo Vídeo e Criação](../roundups/video-mcp-token-benchmark.md) | [Benchmark de 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Índice](../index.md)

# Benchmark de Tokens do Adobe Premiere Pro MCP: 283 Ferramentas, 38.042 Tokens e a Armadilha do Modo de Busca

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, [GitHub](https://github.com/mikaozhao-dot/hardfence)). Todos os números abaixo vêm de sondagem local reproduzível de `tools/list`. O `hardfence` possui compromissos reais (apenas `stdio`, exigência de Python `>=3.11`, ausência de Web UI ou proxy HTTP/OAuth e truncamento rígido de resposta em `16KB` em vez de compressão JSON sem perdas), e todas as alternativas são avaliadas de forma justa com base em méritos de engenharia verificados.

Conectar um agente de IA ao **Adobe Premiere Pro** via Model Context Protocol (MCP) transforma a montagem de linha do tempo, o corte de clipes, a atenuação automática de áudio (ducking) e a sobreposição de textos `.mogrt` em chamadas determinísticas de ferramentas. Ainda assim, alternar o `hetpatel-11/Adobe_Premiere_Pro_MCP` para o modo de conjunto completo de ferramentas dentro de uma pilha real de pós-produção consome o orçamento de contexto da Rodada 1 quase instantaneamente.

**Fonte de dados:** **Medição local em estação** (`local_measured`) — capturada via sondagem `stdio` local ao vivo (`mcp_probe.probe_server` executando `PREMIERE_MCP_TOOLSET=... npx -y adobe-premiere-pro-mcp`) usando o estimador determinístico de tokens do `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).

---

## Métricas Executivas e Contexto da Estação

| Métrica | Valor | Observações |
| :--- | :---: | :--- |
| **Fonte de dados** | **Medição local em estação** | Captura `stdio` local ao vivo de `tools/list` |
| **Referência de evidência** | `PREMIERE_MCP_TOOLSET=... npx -y adobe-premiere-pro-mcp` | `hetpatel-11/Adobe_Premiere_Pro_MCP` (modo `full`) |
| **Ferramentas expostas (modo `full`)** | **283** | Modo de busca padrão expõe **5** meta-ferramentas (**839** tokens brutos) |
| **Tokens brutos de esquema / rodada** | **38.042** | Injetados no contexto do sistema a cada rodada no modo `full` |
| **Média por ferramenta** | **134** | Puxada para baixo por 168 stubs mínimos de operação |
| **Esquema estático minificado** | **29.280** (−23,0%) | Arrays estruturais e enums sobrevivem à remoção de prosa |
| **Tokens dobrados (`hardfence mcp-diet`)** | **387** | Micronúcleo fixo de 2 ferramentas (`mcp_discover` + `mcp_invoke`) |
| **Redução inicial de esquema** | **99,0%** | `38.042 → 387` tokens/rodada |
| **Rótulos de diagnóstico de inchaço** | `Deep schemas`, `Redundant enums`, `Metadata noise` | Construtores compostos de anúncios + opções de transição/MOGRT |

O Premiere Pro raramente roda isolado. Em nossa estação de produção de referência com 5 servidores — `davinci-resolve` (`37` ferramentas / `39.780` tokens/rodada), `libtv` (`70` ferramentas / `38.413` tokens/rodada), `chrome-devtools` (`33` ferramentas / `9.165` tokens/rodada), `editroom` (`44` ferramentas / `8.502` tokens/rodada) e `gbrain` (`9` ferramentas / `3.471` tokens/rodada) — essas **193 ferramentas consomem 99.331 tokens/rodada**, dobradas pelo `hardfence mcp-diet` para **387 tokens/rodada (-99,6%)**. Adicionar o `comfy-mcp` (**39 ferramentas ≈ `19.341` tokens/rodada**, ou `17.510` em sonda local `v0.10.0`) e o Premiere Pro em modo `full` (`+38.042` tokens/rodada) empurra a sobrecarga inicial para além de **156.000 tokens**.

---

## Arquitetura e Auditoria de Esquema: 283 Ferramentas, 168 Stubs e IPC do CEP

Com `134` tokens por ferramenta, o `adobe-premiere-pro-mcp` parece enxuto ao lado do `davinci-resolve` (`37` ferramentas, `39.780` tokens, `1.075` em média) ou do `after-effects` (`390` em média). O snapshot de esquema `tools/list` de 5.924 linhas revela por que essa média engana:

1. **Heartbeat do Painel CEP + IPC ExtendScript Baseado em Arquivos:** `verify_premiere_connection` inicia ou detecta o Premiere Pro e aguarda o heartbeat do **painel CEP** MCP Bridge. Mutações individuais atravessam um ciclo IPC baseado em arquivo para dentro do ExtendScript — motivo pelo qual `add_to_timeline_batch` (`578` brutos / `232` minificado) observa explicitamente ser ~50x mais rápido ao iterar dentro de uma única passagem ExtendScript em vez de um ciclo por arquivo por clipe, e por que `apply_audio_effect_to_all_clips` aplica um efeito de áudio em todos os clipes ativos da sequência em uma única chamada.
2. **Fachada de Busca Embutida vs. Violação de Limite no Modo `full`:** Mesmo em `PREMIERE_MCP_TOOLSET=full` (`283` ferramentas, `38.042` tokens), as ferramentas #1–#3 formam uma camada própria de descoberta preguiçosa: `search_tools` (BM25 + regex insensível a maiúsculas sobre nome, descrição, categoria e argumentos), `get_tool_schema` e `invoke_tool`. O modo padrão expõe **5 meta-ferramentas (`839` tokens brutos)** para permanecer abaixo do teto de 40 ferramentas do Cursor e do limite de 128 funções da OpenAI. Ativar o modo `full` expõe **283 ferramentas**, excedendo o teto do Cursor em **>7×** e o da OpenAI em **>2,2×**.
3. **168 Stubs Mínimos Mascarando Construtores Pesados:** Exatamente **168 das 283 ferramentas** são stubs mínimos prefixados com `"Premiere Pro expanded operation: ..."` e `"additionalProperties": {}` (como `set_uniform_scale`, `freeze_frame`, `nest_clips`, `consolidate_and_transfer`), puxando a média para baixo enquanto construtores compostos incham.
4. **Contornos ExtendScript dentro do Esquema:**
   - **Contorno `ffmpeg` em `detect_silence`:** A API ExtendScript do Premiere não possui leitura de nível de áudio ou RMS (ferramentas de áudio apenas escrevem ganho, nunca leem medidores). Assim, `detect_silence` invoca localmente via `child_process` o `ffmpeg` (`silencedetect`), e depois corta com `split_clip`, `ripple_delete` ou `razor_timeline_at_time`.
   - **Sobreposições `.mogrt` obrigatórias:** `add_text_overlay` (`601` brutos / `422` minificado) registra que o Premiere não cria títulos apenas a partir de texto bruto — um `.mogrt` (`mogrtPath`) é obrigatório, alimentando slots `AE.ADBE Text` (`text`–`text4`).

### As 5 Ferramentas Mais Pesadas (`PREMIERE_MCP_TOOLSET=full`)

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Por que é Pesada |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `build_brand_spot_from_mogrt_and_assets` | **1.272** | **873** | Arrays aninhados `clipPlan`, slots MOGRT, enums de transição, `applyDefaultPolish` |
| 2 | `assemble_product_spot` | **1.140** | **732** | Plano de timeline multiativo, ritmo, configuração de áudio e títulos |
| 3 | `add_text_overlay` | **601** | **422** | `mogrtPath` obrigatório, 4 slots de texto, posicionamento e parâmetros de tempo |
| 4 | `add_to_timeline_batch` | **578** | **232** | Array em lote de clipes para execução ExtendScript em passagem única |
| 5 | `setup_ducking` | **500** | **334** | Encapsula `add_audio_keyframes` com 4 keyframes por entrada em `duckingWindows` |

---

## Análise de Custo: Camada 1 (`tools/list`) vs. Camada 2 (`tools/call`)

- **Camada 1 (`38.042` brutos / `29.280` minificado):** A redução estática de prosa economiza apenas **−23,0%**. Embora o modo de busca padrão de 5 ferramentas reduza o Premiere isolado para `839` tokens, estações multi-servidor rodando Resolve (`39.780`), After Effects (`22.250`) ou LibTV (`38.413`) empilham fachadas de busca separadas se não forem unificadas. O `hardfence mcp-diet` colapsa **todos** os servidores `stdio` locais configurados em um único micronúcleo de **387 tokens** (`mcp_discover` + `mcp_invoke`), eliminando penalidades de `100k+` tokens por cache expirado quando renderizações do Media Encoder excedem o TTL de 5 minutos ou um painel CEP reinicia.
- **Camada 2 (`tools/call`):** `list_project_items` (`includeBins: true, includeMetadata: true`), `list_sequence_tracks` (cada GUID de clipe e propriedade de efeito) e arrays por clipe retornados por `apply_audio_effect_to_all_clips` são reenviados em múltiplas rodadas no histórico da conversa.

---

## Comparação Justa entre 6 Soluções para Redução de Tokens MCP

| Solução | Camada Principal | Transportes / Clientes | Mecanismo e Economia | Pontos Fortes | Compromissos Honestos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1 | Apenas Claude API e Claude Code | Regex/BM25 no servidor; economia inicial de **~85%** | Zero middleware local; preserva prompt cache do Claude | Preso à Anthropic; sem suporte em Cursor/Codex/Antigravity; sem compressão na Camada 2 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Camada 1 | Qualquer MCP (`stdio`, Streamable HTTP, SSE, OAuth) | Núcleo Rust (`get_tool_schema` + `invoke_tool`) + `--shrinkfit`; economia de **70%–97%** | Lida com HTTP/SSE/OAuth remotos + `stdio`; compressão ajustável | Binários nativos compilados Rust/PyO3/napi-rs; sem auditoria offline de faturamento de sessão |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1 + Segurança | Qualquer MCP (`stdio`, HTTP, SSE) | Daemon Go + BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA | Quarentena TPA e varredura SARIF; contorna tetos de 40/128 | Ciclo de vida pesado de daemon/Web UI para editores solo; sem compressão JSON sem perdas |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Isolamento Camada 1 | Qualquer MCP (`stdio`, HTTP, SSE) | Docker/Node.js + BD + Web GUI com divisão por namespace/workspace | Separação visual limpa entre perfis `"Vídeo"` e `"Código"` | Sem dobramento automático por rodada dentro de workspace ativo; atrasos de manutenção upstream |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Camada 2** | Qualquer cliente `stdio` | JSON estrutural sem perdas (`__terse_dict__` + `__terse_table__`); **59,1%** GitHub / **40%–80%+** JSON verboso | Comprime sem perdas `list_project_items` e arrays de faixas; empilha de forma limpa | **0%** de redução de esquema na Camada 1; adiciona sobrecarga inicial de formato; precisa de dobrador Camada 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`, *autor*) | Camada 1 + Limite `16KB` + Auditoria | Qualquer cliente `stdio` | Python puro `>=3.11` stdlib `<0.2ms` BM25 (`387` tokens/rodada) + trava `16KB` (`16.384 B`) + `token-autopsy`; **99,0%** no PR (**99,6%** 5 servidores) | Zero dependências externas; 0 chamadas de rede verificadas por AST; une dobramento com perícia de cache | **Apenas `stdio`** (sem Web UI, HTTP ou OAuth); requer **Python `>=3.11`**; truncamento rígido em `16KB` em vez de compressão JSON sem perdas |

---

## Autoauditoria em 60 Segundos e Matriz de Decisão

```bash
# 1. Meça esquemas a frio offline (mantenha o Premiere Pro + painel CEP abertos)
uvx hardfence mcp-audit

# 2. Verifique 7 dias de logs de agentes para colapsos de cache e respostas gigantes
uvx hardfence autopsy --days 7
```

| Fluxo de Trabalho no Premiere Pro | Configuração Recomendada | Por quê |
| :--- | :--- | :--- |
| **Apenas Claude Code, servidor solo do Premiere** | Modo de busca do Premiere (`839` tokens) ou Anthropic `defer_loading` | Zero proxies extras; bem abaixo dos limites de ferramentas |
| **Pilha NLE multi-servidor (`PR` + `AE` + `Resolve` + `ComfyUI`)** | `hardfence mcp-diet` (`387` tokens/rodada) ou `mcp-compressor` | Colapsa todos os servidores `stdio` locais em um único micronúcleo |
| **Despejos pesados de JSON de bins e faixas em edições longas** | Dobrador Camada 1 + **Terse** empilhado | Corta esquemas da Rodada 1 e comprime arrays de clipes/faixas sem perdas |
| **MCPs remotos HTTP/OAuth ou plugins não confiáveis** | `mcp-compressor` ou `mcpproxy-go` | Transporte nativo HTTP/OAuth ou quarentena TPA |

---

## Perguntas Frequentes (FAQ)

### 1. Por que o Premiere Pro MCP tem média de 134 tokens por ferramenta e ainda assim custa 38.042 tokens?
Porque **168 das 283 ferramentas** no modo `full` são stubs mínimos `"Premiere Pro expanded operation: ..."` com esquemas vazios `additionalProperties: {}`. Eles baixam a média enquanto construtores compostos (`build_brand_spot_from_mogrt_and_assets` com `1.272` tokens, `assemble_product_spot` com `1.140` tokens) empurram o catálogo para `38.042` tokens e excedem os limites do Cursor (40) e da OpenAI (128).

### 2. Por que usar o `mcp-diet` (387 tokens) se o Premiere Pro já tem um modo de busca de 5 ferramentas (839 tokens)?
O modo de busca embutido ajuda quando o Premiere roda sozinho. Em estações multi-servidor rodando `davinci-resolve` (`39.780`), `after-effects` (`22.250`) e `libtv` (`38.413`), fachadas separadas por servidor multiplicam meta-ferramentas. O `mcp-diet` unifica todos os servidores `stdio` locais atrás de uma única interface compartilhada de `387` tokens.

### 3. Por que o `detect_silence` invoca o `ffmpeg` em vez de ler medidores de áudio do Premiere?
A API ExtendScript do Premiere Pro apenas escreve níveis de áudio (`adjust_audio_levels`, `setup_ducking`) e não expõe API de leitura de RMS/nível. Portanto, `detect_silence` roda o `ffmpeg` local (`silencedetect`) e corta via comandos ExtendScript de linha do tempo.

### 4. O `mcp-audit` consegue medir o Premiere Pro MCP sem enviar dados de projeto?
Sim. Mantenha o Premiere Pro e seu painel CEP abertos para que o servidor `stdio` local exponha seu catálogo completo e execute `uvx hardfence mcp-audit` — Python stdlib puro, zero dependências externas, zero chamadas de rede.

---

## Benchmarks Relacionados e Navegação

- **Benchmark Principal:** [Benchmark Real de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- **Resumo da Categoria:** [Benchmark de Tokens MCP de Vídeo e Criação](../roundups/video-mcp-token-benchmark.md)
- **Ferramentas Similares de Pós-Produção:** [Adobe After Effects MCP](../tools/after-effects.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [EditRoom MCP](../tools/editroom.md)
- **Diretório Completo:** [Índice de Benchmarks em Português](../index.md)
