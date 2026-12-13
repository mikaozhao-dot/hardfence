[English](../../en/tools/after-effects.md) | [简体中文](../../zh-CN/tools/after-effects.md) | [Resumo Vídeo e Criação](../roundups/video-mcp-token-benchmark.md) | [Benchmark de 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Índice](../index.md)

# Benchmark de Tokens do Adobe After Effects MCP: 57 Ferramentas, 22.250 Tokens e por que Esquemas de Keyframe Resistem ao Corte Estático

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, [GitHub](https://github.com/mikaozhao-dot/hardfence)). Todos os números abaixo vêm de sondagem local reproduzível de `tools/list`. O `hardfence` possui compromissos reais (apenas `stdio`, exigência de Python `>=3.11`, ausência de Web UI ou proxy HTTP/OAuth e truncamento rígido de saída em `16KB` em vez de serialização JSON sem perdas), e todas as seis alternativas são avaliadas de forma justa.

Automatizar o **Adobe After Effects** via Model Context Protocol (MCP) permite que um agente de IA crie composições, vincule templates orientados a dados, esculpa curvas de atenuação Bezier e dispare jobs headless no `aerender`. Ainda assim, o After Effects expõe um dos esquemas estruturais mais densos do ferramental criativo: em 57 ferramentas, o `after-effects-mcp@1.13.0` queima **22.250 tokens por rodada** — e remover prosa mal encolhe seu tamanho.

**Fonte de dados:** **Medição local em estação** (`local_measured`) — capturada via sondagem `stdio` ao vivo (`mcp_probe.probe_server` executando `npx -y after-effects-mcp@1.13.0`) usando o estimador determinístico de tokens do `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).

---

## Métricas Executivas e Contexto da Estação

| Métrica | Valor | Observações |
| :--- | :---: | :--- |
| **Fonte de dados** | **Medição local em estação** | Captura `stdio` local ao vivo de `tools/list` |
| **Referência de evidência** | `npx -y after-effects-mcp@1.13.0` | npm `after-effects-mcp@1.13.0` (`a-y-ibrahim/after-effects-mcp`) |
| **Ferramentas expostas** | **57** | Compare com `Dakkshin/after-effects-mcp` (1.003★): 13 defs `server.tool()` em `src/index.ts` |
| **Tokens brutos de esquema / rodada** | **22.250** | Excede o teto de 40 ferramentas do Cursor |
| **Média por ferramenta** | **390** | Impulsionada por esquemas de suavização Bezier, áudio e templates |
| **Esquema estático minificado** | **16.355** (−26,5%) | Esquemas `keyframeOptions` resistem à remoção de descrições |
| **Tokens dobrados (`hardfence mcp-diet`)** | **387** | Consolidado em `mcp_discover` + `mcp_invoke` |
| **Redução inicial de esquema** | **98,3%** | `22.250 → 387` tokens/rodada |
| **Rótulos de diagnóstico de inchaço** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Uniões replicadas `keyframeOptions` e especificações de vínculo de templates |

Em nossa estação de produção de referência com 5 servidores — `davinci-resolve` (`37` ferramentas / `39.780` tokens/rodada), `libtv` (`70` ferramentas / `38.413` tokens/rodada), `chrome-devtools` (`33` ferramentas / `9.165` tokens/rodada), `editroom` (`44` ferramentas / `8.502` tokens/rodada) e `gbrain` (`9` ferramentas / `3.471` tokens/rodada) — essas **193 ferramentas consomem 99.331 tokens/rodada**, dobradas pelo `hardfence mcp-diet` para **387 tokens/rodada (-99,6%)**. Empilhar o `comfy-mcp` (**39 ferramentas ≈ `19.341` tokens/rodada**, ou `17.510` em sonda local `v0.10.0`) e o `after-effects` (`+22.250` tokens/rodada) leva a sobrecarga inicial para além de **140.000 tokens**.

---

## Arquitetura e por que `22.250 → 16.355` Bate em um Muro de Redução Estática

Inspecionar o snapshot de esquema de 3.024 linhas do `after-effects-mcp@1.13.0` revela sua arquitetura IPC e por que a redução de prosa trava:

1. **Painel CEP Bridge + Pasta Compartilhada + Fila `aerender`:** `check-bridge` verifica o painel CEP AE MCP Bridge e uma *pasta bridge compartilhada* para IPC ExtendScript via arquivos. `execute-script` envolve ExtendScript arbitrário (`app`, `app.project`) em `app.beginUndoGroup`, enquanto `run-script` e `get-results` tratam inspeções somente leitura. Para renderização, `start-render` bloqueia a interface do After Effects, enquanto `render-aerender` salva o `.aep` (`saveFirst: true`) e inicia um worker headless `aerender` rastreado por PID via `render-status`.
2. **Por que `keyframeOptions` Resiste ao Formato Minificado (−26,5% no Total, <15% em Ferramentas de Keyframe):** `set-effect-property` (`1.303 → 1.115`, **−14,4%**) e `set-effect-keyframe` (`1.261 → 1.074`, **−14,8%**) embutem esquemas temporais e espaciais Bezier **`keyframeOptions`** aninhados: `easyEase`, `easyEaseInfluence` (`0.1–100`), `interpolationIn`/`interpolationOut` (`linear`/`bezier`/`hold`), `temporalContinuous`, `temporalAutoBezier`, `roving`, `spatialTangentsIn`/`spatialTangentsOut`, `spatialContinuous`, `spatialAutoBezier` e uniões **`anyOf`** em `easeIn`/`easeOut` (objeto único `{speed, influence}` ou array por dimensão `[{speed, influence}]`). Palavras-chave estruturais de JSON Schema e limites numéricos não podem ser removidos por redutores de descrição. `animate-to-audio` (`1.634` / `1.108`) e `animate-from-data` (`1.592` / `1.114`) replicam `keyframeOptions` junto com opções de normalização (`outputMin`, `outputMax`, `curve`, `smoothingWindow`, `peakDecaySeconds`). Como o [Premiere Pro MCP](../tools/premiere-pro.md), `analyze-audio-waveform` e `animate-to-audio` leem WAV nativamente e acionam o `ffmpeg` (`AE_FFMPEG_PATH`) para MP3/M4A/AAC ou faixas de vídeo.
3. **Vínculo de Dados de 500 Linhas e Divergência de Pacotes:** `populate-template` (`1.355` / `582`) vincula até `500` `rows` em pré-composições aninhadas via arrays recursivos `path` e compartilha detecção automática de árabe/RTL (`direction: auto|rtl|ltr`) com `create-text-layer` e `localize-comp` (`819` brutos). Observe a divisão do ecossistema: `Dakkshin/after-effects-mcp` (1.003★ no GitHub) define **13** entradas `server.tool()` em `src/index.ts`, enquanto o pacote npm `after-effects-mcp@1.13.0` (`a-y-ibrahim/after-effects-mcp`) expõe **57** ferramentas.

### As 5 Ferramentas Mais Pesadas (`after-effects-mcp@1.13.0`)

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Queda | Motor Estrutural |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `animate-to-audio` | **1.634** | **1.108** | −32,2% | Parâmetros de banda/suavização de áudio + `keyframeOptions` replicado |
| 2 | `animate-from-data` | **1.592** | **1.114** | −30,0% | Normalização de array de dados + união `anyOf` em `keyframeOptions` |
| 3 | `populate-template` | **1.355** | **582** | −57,0% | Vínculos recursivos `path` em pré-comp, lotes de 500 linhas, opções RTL |
| 4 | `set-effect-property` | **1.303** | **1.115** | **−14,4%** | Árvore Bezier temporal e espacial `keyframeOptions` |
| 5 | `set-effect-keyframe` | **1.261** | **1.074** | **−14,8%** | `keyframeOptions` idêntico + especificações de `matchName` do efeito |

---

## Análise de Custo: Camada 1 (`tools/list`) vs. Camada 2 (`tools/call`)

- **Camada 1 (`22.250 → 16.355` minificado):** Como a versão minificada esbarra em um piso de `16.355` tokens, somente a descoberta preguiçosa elimina o desperdício na Rodada 1. O `hardfence mcp-diet` dobra todas as 57 ferramentas para **`387` tokens/rodada (−98,3%)**, carregando `set-effect-property` (`1.115` minificado) apenas quando `mcp_discover` solicita — evitando penalidades de gravação de cache de `22.250` tokens (ou `100k+`) sempre que pré-visualizações em RAM ou execuções de `aerender` ultrapassam o TTL de 5 minutos do Prompt Cache.
- **Camada 2 (`tools/call`):** O AE sofre inchaço duplo em tempo de execução: JSON enorme de DOM/efeitos (`list-available-effects` usa `maxResults: 5000` por padrão, teto `20000`; `list-project-items` até `2000`; `list-layer-effects` `maxDepth: 8`; `inspect-layer` até `500` keyframes/propriedade) somado a injeções multimodais de imagem (`see-frame` até `4096px`, `contact-sheet` até `64` quadros, mapas de diferença de `match-reference`).

---

## Comparação Justa entre 6 Soluções para Redução de Tokens MCP

| Solução | Camada Principal | Transportes / Clientes | Mecanismo e Economia | Pontos Fortes | Compromissos Honestos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1 | Apenas Claude API e Claude Code | Regex/BM25 no servidor; economia inicial de **~85%** | Zero proxy local; preserva prefixo de cache do Claude | Preso à Anthropic; indisponível em Cursor/Codex/Antigravity; sem compressão na Camada 2 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Camada 1 | Qualquer MCP (`stdio`, Streamable HTTP, SSE, OAuth) | Núcleo Rust (`get_tool_schema` + `invoke_tool`) + `--shrinkfit`; economia de **70%–97%** | HTTP/SSE/OAuth remotos + `stdio`; compressão ajustável | Binários nativos compilados Rust/PyO3/napi-rs; sem perícia offline de faturamento de sessão |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1 + Segurança | Qualquer MCP (`stdio`, HTTP, SSE) | Daemon Go + BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA | Quarentena TPA e varredura SARIF; supera limites de 40/128 | Configuração mais pesada de daemon/Web UI para motion designers solo; sem compressão JSON sem perdas |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Isolamento Camada 1 | Qualquer MCP (`stdio`, HTTP, SSE) | Docker/Node.js + BD + Web GUI com divisão por namespace/workspace | Separação visual de pilhas `"Motion"` vs. `"Dev"` | Sem dobramento automático por rodada dentro de workspace ativo; atrasos de manutenção upstream |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Camada 2** | Qualquer cliente `stdio` | JSON estrutural sem perdas (`__terse_dict__` + `__terse_table__`); **59,1%** GitHub / **40%–80%+** JSON verboso | Comprime sem perdas arrays JSON de `list-available-effects` e `inspect-comp` | **0%** de redução de esquema na Camada 1; adiciona pequeno preâmbulo; requer dobrador Camada 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`, *autor*) | Camada 1 + Limite `16KB` + Auditoria | Qualquer cliente `stdio` | Python puro `>=3.11` stdlib `<0.2ms` BM25 (`387` tokens/rodada) + trava `16KB` (`16.384 B`) + `token-autopsy`; **98,3%** no AE (**99,6%** 5 servidores) | Zero dependências externas; 0 chamadas de rede verificadas por AST; une dobramento com perícia de cache | **Apenas `stdio`** (sem Web UI, HTTP ou OAuth); requer **Python `>=3.11`**; truncamento rígido em `16KB` em vez de serialização JSON sem perdas |

---

## Autoauditoria em 60 Segundos e Matriz de Decisão

```bash
# 1. Audite esquemas stdio ao vivo offline (mantenha After Effects + painel Bridge abertos)
uvx hardfence mcp-audit

# 2. Analise 7 dias de logs de agentes para colapsos de cache e respostas gigantes
uvx hardfence autopsy --days 7
```

| Fluxo no After Effects | Configuração Recomendada | Por quê |
| :--- | :--- | :--- |
| **Apenas Claude Code + servidor leve `Dakkshin` de 13 ferramentas** | Anthropic `defer_loading: true` | Zero middleware local necessário |
| **Estação de motion multicliente (`AE` + `PR` + `Resolve` + `ComfyUI`)** | `hardfence mcp-diet` (`387` tokens/rodada) | Dobramento `stdio` sem deps em todos os servidores criativos + limite `16KB` |
| **Inspeção pesada de JSON em `populate-template` / `inspect-comp`** | Dobrador Camada 1 + **Terse** empilhado | Corta imposto inicial de `keyframeOptions` e comprime arrays JSON sem perdas |
| **HTTP/OAuth remoto ou plugins comunitários não confiáveis** | `mcp-compressor` ou `mcpproxy-go` | Transporte autenticado remoto ou quarentena TPA |

---

## Perguntas Frequentes (FAQ)

### 1. Por que o formato minificado reduz o `after-effects-mcp@1.13.0` em apenas 26,5% (`22.250 → 16.355`)?
Ferramentas como `set-effect-property` (`1.303 → 1.115`, −14,4%) e `set-effect-keyframe` (`1.261 → 1.074`, −14,8%) carregam JSON Schemas estruturais densos em `keyframeOptions` (união `anyOf` escalar vs. array, tangentes espaciais, limites numéricos) que redutores de prosa não conseguem remover.

### 2. Por que alguns benchmarks citam 13 ferramentas para o After Effects MCP em vez de 57?
`Dakkshin/after-effects-mcp` (1.003★ no GitHub) define **13** entradas `server.tool()` em `src/index.ts`, enquanto o pacote npm publicado `after-effects-mcp@1.13.0` (`a-y-ibrahim/after-effects-mcp`) sondado aqui expõe **57** ferramentas (`22.250` tokens brutos).

### 3. O truncamento de `16KB` do `hardfence` quebra `list-available-effects`?
Saídas acima de `16.384 B` são truncadas de forma limpa com dicas de paginação para que uma chamada acidental `maxResults: 5000` não derrube o contexto. Mantenha `maxResults` conservador (`50`–`100`) ou empilhe o **Terse** para JSON compacto sem perdas.

### 4. Agentes devem chamar `start-render` ou `render-aerender`?
Prefira `render-aerender`: ele inicia um processo `aerender` headless em segundo plano sobre o `.aep` salvo e permite que `render-status` monitore o progresso sem travar a interface do After Effects nem o painel CEP Bridge.

---

## Benchmarks Relacionados e Navegação

- **Benchmark Principal:** [Benchmark Real de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- **Resumo da Categoria:** [Benchmark de Tokens MCP de Vídeo e Criação](../roundups/video-mcp-token-benchmark.md)
- **Ferramentas Similares de Pós-Produção:** [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md)
- **Diretório Completo:** [Índice de Benchmarks em Português](../index.md)
