[English](../../en/tools/final-cut-pro.md) | [简体中文](../../zh-CN/tools/final-cut-pro.md) | [Resumo Vídeo e Criação](../roundups/video-mcp-token-benchmark.md) | [Benchmark de 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Índice](../index.md)

# Benchmark de Tokens do Final Cut Pro MCP (`fcp-mcp-server`): Por que 15 Ferramentas Multiplexadas Consomem 9.171 Tokens

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, [GitHub](https://github.com/mikaozhao-dot/hardfence)). Todos os números abaixo vêm de sondagem local reproduzível de `tools/list`. O `hardfence` possui compromissos reais (apenas `stdio`, exigência de Python `>=3.11`, ausência de Web UI ou proxy HTTP/OAuth e truncamento rígido de resposta em `16KB` em vez de serialização JSON sem perdas), e todas as seis alternativas são avaliadas de forma justa.

No macOS, o **Final Cut Pro MCP (`fcp-mcp-server`)** evita pontes frágeis de painel CEP editando pacotes FCPXML e `.fcpxmld` diretamente em disco, e consolida dezenas de operações em **15 ferramentas roteadas por ação**. Apesar dessa superfície compacta, uma sonda local ao vivo mede **9.171 tokens brutos por rodada** (**611 tokens por ferramenta**) — mais da metade dentro de uma única ferramenta.

**Fonte de dados:** **Medição local em estação** (`local_measured`) — capturada via sondagem `stdio` ao vivo (`mcp_probe.probe_server` executando `uvx fcp-mcp-server`) usando o estimador determinístico de tokens do `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).

---

## Métricas Executivas e Contexto da Estação

| Métrica | Valor | Observações |
| :--- | :---: | :--- |
| **Fonte de dados** | **Medição local em estação** | Captura `stdio` local ao vivo de `tools/list` |
| **Referência de evidência** | `uvx fcp-mcp-server` | Servidor `stdio` no PyPI `fcp-mcp-server` |
| **Ferramentas expostas** | **15** | Multiplexador de grão grosso roteado por ação |
| **Tokens brutos de esquema / rodada** | **9.171** | Impulsionado majoritariamente por `edit` (`4.798` tokens) |
| **Média por ferramenta** | **611** | Média por ferramenta maior que `libtv` (`549`) ou `after-effects` (`390`) |
| **Esquema estático minificado** | **6.762** (−26,3%) | `edit` encolhe apenas de `4.798 → 4.596` (−4,2%) |
| **Tokens dobrados (`hardfence mcp-diet`)** | **387** | Esquema ocioso da Rodada 1 dobrado em `mcp_discover` + `mcp_invoke` |
| **Redução inicial de esquema** | **95,8%** | `9.171 → 387` tokens/rodada |
| **Rótulos de diagnóstico de inchaço** | `Verbose prose`, `Redundant enums` | Duplicação condicional `allOf` / `if-then` dentro de `edit` |

Isolado, `9.171` tokens parece modesto ao lado de [Premiere Pro MCP](../tools/premiere-pro.md) (`38.042`) ou [DaVinci Resolve MCP](../tools/davinci-resolve.md) (`39.780`). Em nossa estação de produção com 5 servidores — `davinci-resolve` (`37` / `39.780`), `libtv` (`70` / `38.413`), `chrome-devtools` (`33` / `9.165`), `editroom` (`44` / `8.502`) e `gbrain` (`9` / `3.471`) — **193 ferramentas consomem 99.331 tokens/rodada**, dobradas pelo `hardfence mcp-diet` para **387 tokens/rodada (-99,6%)**. Adicionar o `comfy-mcp` (**39 ferramentas ≈ `19.341` tokens/rodada**, ou `17.510` em sonda local `v0.10.0`) e o `fcp-mcp-server` (`+9.171` tokens/rodada) leva a sobrecarga inicial para além de **127.800 tokens**.

---

## Arquitetura: Segurança File-First FCPXML e por que a Multiplexação Falhou em `edit`

A leitura do snapshot de esquema de 1.609 linhas do `fcp-mcp-server` revela duas grandes lições arquiteturais:

1. **Motor File-First FCPXML / `.fcpxmld` + Travamento `expected_sha256`:** Ao contrário do [Premiere Pro MCP](../tools/premiere-pro.md) e do [After Effects MCP](../tools/after-effects.md), o `fcp-mcp-server` não injeta ExtendScript em uma UI desktop em execução. Toda escrita gera um **novo arquivo irmão numerado** (nunca mutando no lugar), apoiado por `organize.undo` (diário `undone/`) e cache SQLite local (`index.db`, desativável via `FCP_MCP_INDEX=off`). Quase toda operação com `filepath` aceita **`expected_sha256`**, conferindo o hash reportado por escritas e `inspect.analyze_timeline` para rejeitar edições obsoletas. A entrega usa `deliver.push_to_fcp` (exigindo revisão prévia salvo `confirm_unreviewed=true`) e `watch` (`watch_start`/`watch_pull` para XMLs exportados via `Cmd-E`).
2. **Por que 15 Ferramentas Roteadoras Ainda Queimam `9.171` Tokens (`edit` = 52,3%):** O `fcp-mcp-server` agrupa tudo em 15 roteadores (`inspect`, `diagnose`, `edit`, `mark`, `generate`, `transcript`, `deliver`, `preview`, `watch`, `index`, `scenes`, `organize`, `find`, `view`, `gen`), mas **`edit` sozinho queima `4.798` tokens brutos (`4.596` minificado) — 52,3% do servidor**, encolhendo apenas **4,2%** no formato minificado. `edit` multiplexa **27 ações** em `action.enum` e embute uma árvore Draft-07/2020-12 **`allOf` / `if-then`** para 6 ações de keyframe/velocidade (`set_animation_curve`, `set_keyframes`, `delete_keyframes`, `batch_keyframes`, `set_speed_curve`, `reset_speed`). Pior ainda: dentro de `set_keyframes` e `batch_keyframes`, um `allOf` aninhado repete 5 ramos distintos `if property == "position" | "scale" | "rotation" | "opacity" | "volume"` com regras idênticas de `interp`/`curve` (`["linear"]`) e `not`, além de controles Bezier `control_in`/`control_out`, regexes de tempo racional (`^\d+(?:/[1-9]\d*)?s$`) e `tolerance`. Redutores de descrição não removem palavras-chave estruturais `allOf`/`if`/`then`/`not`.
3. **Visões Multimodais, Transcrição e Preenchimento Generativo:** `view` expõe UI MCP Apps `_meta.ui.resourceUri: "ui://fcp/timeline"`; `preview` renderiza proxies `burn_in` em 720p, folhas de contato `phone` e quadros `look`; `transcript` roda fala-para-texto local para corte baseado em texto; `scenes` usa `PySceneDetect` ou `ffmpeg`; e `gen` implementa preenchimento generativo cotação-e-confirmação (`fal`: `kling-2.5`/`wan-2.5`; `gemini`: `veo-3.1`) protegido por `quote_id + confirm=true`, `FCP_MCP_GEN_MAX_USD` (`$5` padrão) e `ffprobe`.

### As 5 Ferramentas Mais Pesadas (`fcp-mcp-server`)

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Participação | Motor Primário do Esquema |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `edit` | **4.798** | **4.596** | **52,3%** | Enum de 27 ações + árvores aninhadas `allOf`/`if-then` de keyframe e curva de velocidade |
| 2 | `inspect` | **587** | **442** | 6,4% | 15 ações de leitura + ramos `allOf` em `list_keyframes` e `list_speed_points` |
| 3 | `gen` | **386** | **114** | 4,2% | Opções cotação-e-confirmação e descrições de modelos `fal`/`gemini` |
| 4 | `organize` | **363** | **124** | 4,0% | Descrições de gestão de pacotes, `undo` e limpeza de arquivos irmãos |
| 5 | `find` | **331** | **113** | 3,6% | Parâmetros de busca entre clipes e transcrições |

---

## Análise de Custo: Camada 1 (`tools/list`) vs. Camada 2 (`tools/call`)

- **Camada 1 (`9.171 → 387` dobrado, −95,8%):** O `fcp-mcp-server` prova que menos ferramentas isoladamente não evitam inchaço na Camada 1 quando um multiplexador embute árvores condicionais `allOf`/`if-then`. O `hardfence mcp-diet` reduz o custo da Rodada 1 ociosa de `9.171 → 387` tokens. **Ressalva honesta em tempo de execução:** assim que o agente chama `mcp_discover("edit")`, aquela rodada recebe o esquema minificado de **`4.596` tokens** de `edit` sob demanda, pois seu esquema condicional não pode ser comprimido além disso.
- **Camada 2 (`tools/call`):** `view.view_timeline` (trilhas, marcadores, palavras em cache, tiras de filme), `inspect` (`list_clips`, `list_keyframes`), imagens inline de `preview` e arrays de `transcript` aumentam rapidamente o histórico da conversa. Empilhar o **Terse** comprime JSON repetitivo de `list_clips` sem perdas, complementando a barreira de truncamento de `16KB` do `hardfence`.

---

## Comparação Justa entre 6 Soluções para Redução de Tokens MCP

| Solução | Camada Principal | Transportes / Clientes | Mecanismo e Economia | Pontos Fortes | Compromissos Honestos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1 | Apenas Claude API e Claude Code | Regex/BM25 no servidor; economia inicial de **~85%** | Zero proxy local; preserva prefixo de cache do Claude | Preso à Anthropic; indisponível em Cursor/Codex/Antigravity; sem compressão na Camada 2 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Camada 1 | Qualquer MCP (`stdio`, Streamable HTTP, SSE, OAuth) | Núcleo Rust (`get_tool_schema` + `invoke_tool`) + `--shrinkfit`; economia de **70%–97%** | HTTP/SSE/OAuth remotos + `stdio`; compressão ajustável | Binários nativos compilados Rust/PyO3/napi-rs; sem perícia offline de faturamento de sessão |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1 + Segurança | Qualquer MCP (`stdio`, HTTP, SSE) | Daemon Go + BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA | Quarentena TPA e varredura SARIF; supera tetos de 40/128 | Configuração pesada de daemon/Web UI para editores solo de FCP no macOS; sem compressão JSON sem perdas |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Isolamento Camada 1 | Qualquer MCP (`stdio`, HTTP, SSE) | Docker/Node.js + BD + Web GUI com divisão por namespace/workspace | Separação visual de pilhas `"Edição FCP"` vs. `"Código"` | Sem dobramento automático por rodada dentro de workspace ativo; atrasos de manutenção upstream |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Camada 2** | Qualquer cliente `stdio` | JSON estrutural sem perdas (`__terse_dict__` + `__terse_table__`); **59,1%** GitHub / **40%–80%+** JSON verboso | Comprime sem perdas arrays de `inspect.list_clips` e `transcript` | **0%** de redução na Camada 1 (não encolhe os `4.798` tokens de `edit`); precisa de dobrador Camada 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`, *autor*) | Camada 1 + Limite `16KB` + Auditoria | Qualquer cliente `stdio` | Python puro `>=3.11` stdlib `<0.2ms` BM25 (`387` tokens/rodada) + trava `16KB` (`16.384 B`) + `token-autopsy`; **95,8%** no FCP (**99,6%** 5 servidores) | Zero dependências externas; 0 chamadas de rede verificadas por AST; une dobramento com perícia de cache | **Apenas `stdio`** (sem Web UI, HTTP ou OAuth); requer **Python `>=3.11`**; truncamento rígido em `16KB` em vez de serialização JSON sem perdas |

---

## Autoauditoria em 60 Segundos e Matriz de Decisão

```bash
# 1. Meça offline o peso dos esquemas MCP ativos (zero chamadas de rede)
uvx hardfence mcp-audit

# 2. Analise 7 dias de logs de agentes para colapsos de cache e despejos gigantes
uvx hardfence autopsy --days 7
```

| Fluxo no Final Cut Pro | Configuração Recomendada | Por quê |
| :--- | :--- | :--- |
| **Apenas Claude Code + FCP solo** | Anthropic `defer_loading: true` | Adia `edit` até rodadas de edição com zero proxy local |
| **Estação macOS multi-servidor (`FCP` + `Resolve` + `AE` + `ComfyUI`)** | `hardfence mcp-diet` (`387` tokens/rodada) | Elimina linha de base inicial de `100k+` entre todos os servidores `stdio` locais |
| **Timelines longas de documentário (`list_clips` + `transcript`)** | Dobrador Camada 1 + **Terse** empilhado | Corta esquemas da Rodada 1 e comprime JSON repetitivo de clipes sem perdas |
| **Equipes misturando MCPs remotos HTTP/OAuth ou regras TPA** | `mcp-compressor` ou `mcpproxy-go` | Streamable HTTP/OAuth nativo ou quarentena TPA |

---

## Perguntas Frequentes (FAQ)

### 1. Por que o `fcp-mcp-server` queima 9.171 tokens com apenas 15 ferramentas?
Porque **`edit` sozinho consome 4.798 tokens brutos (52,3% do servidor)**, multiplexando 27 ações sob blocos condicionais aninhados Draft-07/2020-12 `allOf` / `if-then`.

### 2. Por que o esquema minificado reduziu `edit` em apenas 4,2% (`4.798 → 4.596`)?
O processo minificado remove prosa de `description`, enquanto o volume de `edit` vem de palavras-chave estruturais `allOf`/`if`/`then`/`not`, regexes de tempo racional e 5 ramos de propriedade duplicados dentro de `set_keyframes` e `batch_keyframes`.

### 3. O Final Cut Pro precisa estar aberto para rodar `uvx hardfence mcp-audit`?
Não. O `fcp-mcp-server` é um servidor file-first baseado em FCPXML / `.fcpxmld`, portanto responde imediatamente a sondagens `tools/list` mesmo com a interface gráfica do FCP fechada.

### 4. O que acontece quando o `mcp-diet` descobre `edit` durante uma rodada de edição?
Rodadas fora de edição permanecem em `387` tokens no total. Quando um agente chama `mcp_discover("edit")`, o `mcp-diet` serve o esquema minificado de `4.596` tokens de `edit` sob demanda apenas para aquela rodada.

---

## Benchmarks Relacionados e Navegação

- **Benchmark Principal:** [Benchmark Real de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- **Resumo da Categoria:** [Benchmark de Tokens MCP de Vídeo e Criação](../roundups/video-mcp-token-benchmark.md)
- **Ferramentas Similares de Pós-Produção:** [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Adobe After Effects MCP](../tools/after-effects.md)
- **Diretório Completo:** [Índice de Benchmarks em Português](../index.md)
