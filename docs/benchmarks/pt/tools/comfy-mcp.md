[English](../../en/tools/comfy-mcp.md) | [简体中文](../../zh-CN/tools/comfy-mcp.md) | [Resumo Vídeo e Criação](../roundups/video-mcp-token-benchmark.md) | [Benchmark de 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Índice](../index.md)

# Benchmark de Tokens do ComfyUI MCP (`comfy-mcp`): 39 Ferramentas, ≈ 19.341 Tokens/Rodada e a Falha de 109 KB no Limite de Saída

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Encapsular o `comfy-cli` atrás de um servidor MCP transforma pipelines de nós do ComfyUI em uma fábrica de imagens e vídeos operada por agente: buscando templates, inspecionando conexões `object_info`, ajustando slots de fluxo de trabalho, validando grafos e consultando jobs `prompt_id` no Claude Code ou Cursor. Ainda assim, habilitar o **`comfy-mcp` adiciona 39 ferramentas ≈ 19.341 tokens de entrada/rodada** (`496` tokens por ferramenta em média) sobre sua pilha MCP existente.

Quando o `comfy-mcp` é montado junto à linha de base residente de 5 servidores da estação (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **`193` ferramentas / `99.331` tokens/rodada**, dobrados para `387` / `-99,6%`), adicionar o `comfy-mcp` (`39` ferramentas ≈ `19.341` tokens/rodada) leva a pilha de 6 servidores a **`232` ferramentas e `118.672` (`>118.000`) tokens/rodada** antes de o agente gerar um único quadro. Mais revelador ainda, o próprio esquema do `comfy-mcp` admite por que limites na Camada 2 importam: sua ferramenta `discover` já derrubou clientes porque o padrão retornava `~63 KB` (`~109 KB` formatado), estourando direto `MAX_MCP_OUTPUT_TOKENS`.

> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo são avaliadas de forma justa com seus pontos fortes reais, compromissos e links de repositório; as limitações do próprio `hardfence` (apenas `stdio`, exigência de Python `>=3.11`, ausência de Web UI ou proxy HTTP/OAuth e truncamento rígido em `16KB` em vez de recodificação JSON sem perdas) são declaradas explicitamente, e todas as medições locais podem ser reproduzidas offline via `uvx hardfence mcp-audit`.

---

## Origem da Medição e Nota de Telemetria Dupla

- **Fonte de dados:** **Medição local em estação** (`local_measured`)
- **Referência de evidência:** Sonda `stdio` local (`mcp_probe.probe_server`) via `comfy_mcp.server:main` (`comfy_mcp` v0.10.0), medida de forma determinística pelo estimador de tokens do `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).
- **Rótulos de diagnóstico de inchaço:** `Verbose prose` (prosa verbosa), `Deep schemas` (esquemas profundos), `Metadata noise` (ruído de metadados)

| Métrica | Valor Medido | Observações |
| :--- | :---: | :--- |
| **Ferramentas expostas (`tool_count`)** | **39** | Encapsula templates `comfy-cli`, `object_info`, slots de workflow, jobs e saídas |
| **Tokens iniciais (Referência Bloqueada R2)** | **≈ 19.341 tokens/rodada** | Linha de base da estação R2 (`496` por ferramenta; eleva pilha de 6 servidores a `118.672` / `>118.000`) |
| **Esquema estático minificado (`minified_tokens`)** | **17.510 → 3.909 tokens/rodada** | Do snapshot ao vivo do `comfy_mcp` v0.10.0 (`-77,7%` minificado sobre `17.510` ao vivo; `19.341` na base bloqueada) |
| **Compactado via `hardfence mcp-diet` (`folded_tokens`)** | **387 tokens/rodada** | Micronúcleo fixo `mcp_discover` + `mcp_invoke` (**`-98,0%`** sobre `19.341`) |

*Nota metodológica e de telemetria:* Na suíte de benchmark bloqueada da estação, o `comfy-mcp` responde por **`39` ferramentas ≈ `19.341` tokens/rodada** (`496` em média, `-98,0%` dobrado para `387`, levando a pilha de 5 servidores de `99.331` tokens para `118.672` / `>118.000` tokens/rodada). Reexecutar a sonda no pacote `comfy_mcp` v0.10.0 instalado localmente produz **`17.510` tokens brutos (`3.909` tokens minificados)** nas mesmas `39` ferramentas — e todas as cinco contagens de `top_heavy_tools` abaixo vêm diretamente desse snapshot ao vivo v0.10.0 (enquanto `19.341` segue como a linha de base travada R2).

---

## Análise Profunda da Arquitetura: Encapsulando `comfy-cli`, Galerias de Templates e Sobrescritas de Slots

O `comfy-mcp` expõe 39 ferramentas envolvendo o `comfy-cli` em descoberta de fluxos (`search_templates`, `get_template`, `fetch_template`, `discover`), inspeção ao vivo de nós (`nodes`, `node_dependencies`, `workflow_deps`), parametrização de JSON de frontend (`list_workflow_slots`, `set_workflow_slot`, `vary_workflow`, `validate_workflow`), execução/ciclo de vida (`run_workflow`, `run_template`, `job`, `free_memory`, `get_logs`) e gestão de ativos/modelos (`search_models`, `download_model`, `fetch_outputs`).

Ao contrário do `libtv` (cujo inchaço é majoritariamente estrutural via `$defs`), o `comfy-mcp` infla a Camada 1 por meio de docstrings extensas com seções `Args:`, `Gotchas:` e `Freshness:` combinadas a parâmetros multimodo e esquemas duplos de sobrescrita (strings `"ADDR=VALUE"` vs. objetos estruturados `$defs`).

### As 5 Ferramentas Mais Pesadas do `comfy-mcp` (Sonda ao Vivo `comfy_mcp` v0.10.0)

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Papel e Motores de Inchaço do Esquema |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `search_templates` | **867** | **153** | **Docstring de 2.401 chars** encapsulando `comfy templates ls` (~558 linhas de galeria) com correspondência em duas passagens, filtro `exclude_api` (separando templates pagos `API` em nuvem dos locais gratuitos) e avisos de cache de 24h. |
| 2 | `nodes` | **770** | **259** | Inspetor multimodo do catálogo `object_info` (`search`, `get`, `list`, `upstream`, `downstream`, `path`, `types`, `categories`) com **13 parâmetros** (`action`, `query`, `name`, `produces`, `accepts`, `category`, `pack`, `label`, `limit`, `from_type`, `to_type`, `max_depth`, `max_paths`). |
| 3 | `set_workflow_slot` | **719** | **213** | Parametriza slots de workflow em formato frontend (`comfy workflow set-slot`) aceitando strings `"ADDR=VALUE"` (com coerção via `json.loads`) ou objetos estruturados **`$defs/SlotOverride`** (`address`, `value`) para preservar strings literais como `"true"` ou `"123"`. |
| 4 | `vary_workflow` | **719** | **237** | Combina listas de valores de slots num workflow frontend (`comfy workflow vary`) para emitir lotes de JSON via **`$defs/SlotVariants`** (`address`, `values`) ou `"ADDR=[...]"`. |
| 5 | `run_workflow` | **694** | **112** | **Docstring de 2.013 chars** encapsulando `comfy run --workflow`: gerencia espera síncrona `wait` vs. polling assíncrono `prompt_id` (`job`), teto de timeout do cliente de `110s`, travas de crédito `confirm_spend` e depuração OOM via `get_logs`. |

---

## Decomposição em Duas Camadas e Falhas Reais no ComfyUI

### Camada 1: Imposto Inicial de Docstrings e Expiração de Cache em Gerações Pesadas

Com **≈ `19.341` tokens/rodada** (`17.510` na sonda ao vivo v0.10.0), o `comfy-mcp` consome quase 10% de uma janela de 200k antes mesmo de o workflow ser escolhido. Pior: `run_workflow` registra explicitamente um teto de espera de `110s` e polling assíncrono `job` para renderizações Wan/Flux/difusão de vídeo que rotineiramente excedem **5 minutos**. Quando uma geração no ComfyUI leva 6–10 minutos ou dispara um OOM de VRAM exigindo `restart_comfyui` + `free_memory`, o Prompt Cache de 5 minutos expira — obrigando seu próximo turno `job(action="status")` ou `get_logs` a pagar novamente a tarifa cheia de gravação de cache sobre `19.341` tokens (ou `118.672` / `>118.000` tokens na pilha criativa de 6 servidores).

### Camada 2: Evidência Explícita do Upstream sobre a Catástrofe do Limite de Saída

O `comfy-mcp` oferece uma das provas mais claras em todo o ecossistema MCP de por que limites de saída na Camada 2 importam. A docstring de `discover` (`comfy_mcp` v0.10.0) declara textualmente:

> *`"The default USED to return all 35 schema bodies — ~63 KB from the CLI and ~109 KB once pretty-printed, which exceeded a standard cap and made the tool uncallable at its own default. Measured on comfy-cli 1.15.0."`*

Como clientes MCP impõem `MAX_MCP_OUTPUT_TOKENS` (tipicamente `25.000` tokens) truncando no meio do JSON, respostas gigantes chegam corrompidas. Outros três riscos na Camada 2 atingem sessões ComfyUI diariamente:

1. **Despejos não paginados de catálogos e grafos:** Chamar `search_templates` sobre ~558 linhas de galeria ou `nodes(action="list")` em uma estação cheia de pacotes de nós personalizados (`object_info`) inunda o histórico com kilobytes de definições.
2. **Prévias de imagem em base64 inline:** Chamar `fetch_outputs(inline_images=True)` retorna payloads de imagem em base64 (limitados apenas por `_INLINE_IMAGE_MAX_BYTES`) diretamente no histórico em vez de usar `url_only=True` ou caminhos em disco via `out_dir`.
3. **Pontos cegos de validação gerando loops de tentativa:** `validate_workflow` alerta explicitamente sobre quatro pontos cegos: `(1)` entradas obrigatórias ausentes, `(2)` subentradas `COMFY_DYNAMICCOMBO_V3`, `(3)` JSONs legados de UI passando com zero nós verificados (`valid: true` salvo se você capturar avisos `non_node_key`) e `(4)` zero estimativa de VRAM/OOM. Além disso, a sintaxe `"6.text=true"` em `set_workflow_slot` força coerção via `json.loads` a menos que `$defs/SlotOverride` seja usado — provocando múltiplas rodadas de retentativa com JSONs extensos.

O `hardfence mcp-diet` dobra todas as 39 ferramentas de `19.341` tokens/rodada para **`387` tokens/rodada (`-98,0%`)**, carrega esquemas de `set_workflow_slot` ou `validate_workflow` intactos sob demanda (preservando os avisos `Gotchas:`, ao contrário do corte estático cego!) e aplica uma barreira determinística de `16KB` (`16.384 B`) com dicas de paginação caso uma consulta sem limite tente despejar `object_info`.

---

## Comparação Justa entre 6 Soluções para Redução de Tokens MCP

| Solução | Alvo Principal | Transportes e Runtime | Impacto Medido / Relatado | Pontos Fortes | Compromissos Honestos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1 (`tools/list`) | API gerenciada / `mcp_toolset` (0 proxy local) | Redução inicial de **~85%** ([Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)) | Zero processos locais; preserva limites do prefixo de prompt cache | Preso à Anthropic API e Claude Code (sem suporte em Cursor, Codex CLI ou Antigravity); não trunca/comprime respostas da Camada 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Camada 1 + Camada 2 opcional (`--shrinkfit`) | `stdio`, `streamable-http`, `sse` + OAuth (Rust + Python/TS) | Redução de **70%–97%** nos esquemas; `--shrinkfit` limita `>20.000` chars | Suporta HTTP/SSE/OAuth remotos (útil para ComfyUI em GPU remota); `--shrinkfit` recuperável | Exige binários nativos Rust/PyO3/napi-rs; sem auditoria offline de faturamento nem perícia de colapso de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1 + Segurança | `stdio`, `streamable-http`, `sse` (daemon Go + Web UI) | Alta redução inicial via BM25; contorna limite de 40 ferramentas do Cursor | Quarentena TPA + varredura SARIF (útil se docs de nós de terceiros tentarem injeção de prompt) | Daemon + Web UI + aprovações de quarentena adicionam peso em execuções solo na estação; sem compressão JSON sem perdas na Camada 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1 (Isolamento de Workspace) | `stdio`, `streamable-http`, `sse` (Node.js + Docker + BD) | Depende da granularidade manual dos Workspaces | Web GUI limpa separando Workspaces AIGC/ComfyUI de Workspaces de Programação | Pilha pesada Docker/Node.js + BD; não dobra as 39 ferramentas dentro de um workspace ComfyUI ativo; repositório aponta atrasos de manutenção |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Camada 2** (`tools/call`) | Apenas `stdio` (Python `terse-mcp`) | **59,1%** em payloads GitHub; **40%–80%+** em JSON verboso; **22,6%** em custos de resultado MCP | Serialização sem perdas `__terse_dict__` + `__terse_table__` reduz arrays repetitivos de `search_templates` / `nodes` | **Não** dobra esquemas iniciais de `tools/list` (`19.341` tokens/rodada permanecem intactos salvo se empilhado com dobrador da Camada 1) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(autor)* | Camada 1 + limite `16KB` + Auditoria | Apenas `stdio` (Python puro `>=3.11` stdlib, 0 deps) | **98,0%** no `comfy-mcp` (`39` ferramentas, `19.341 → 387`); **99,6%** na pilha de 5 servidores (`99.331 → 387`) | 0 dependências externas e 0 chamadas de rede auditadas por AST; dobramento BM25 `<0.2ms` + trava de `16KB` (`16.384 B`) + `token-autopsy` | **Apenas `stdio`** (sem Web UI, Streamable HTTP ou OAuth); requer Python `>=3.11`; truncamento rígido em `16KB` em vez de recodificação sem perdas estilo Terse |

---

## Autoauditoria em 60 Segundos e Guia de Decisão por Cenário

### Meça sua Pegada do ComfyUI MCP Offline

```bash
# 1. Meça a sobrecarga inicial de tools/list entre o comfy-mcp e os servidores locais
uvx hardfence mcp-audit

# 2. Verifique nas sessões históricas se pesam mais colapsos de 5 min ou despejos JSON
uvx hardfence autopsy --days 7

# 3. Dobre os servidores stdio locais em .mcp.json para 387 tokens/rodada
uvx hardfence mcp-diet enable --config .mcp.json
```

### Guia de Decisão

- **ComfyUI rodando em GPU em nuvem remota via Streamable HTTP / SSE / OAuth:** Use **Atlassian Labs `mcp-compressor`** (com `--shrinkfit` ativo) ou **`mcpproxy-go`**.
- **Fluxo exclusivo em Claude Code / Anthropic API:** Ative `defer_loading: true` no `comfy-mcp`.
- **Navegação intensa em JSON de `nodes` / `search_templates` sem perder campos:** Empilhe o **Terse** abaixo de um proxy dobrador de Camada 1, e sempre passe `url_only=True` ou `out_dir` para `fetch_outputs` em vez de `inline_images=True`.
- **Estação local (`comfy-mcp` + DaVinci Resolve + LibTV) entre Cursor / Claude Code / Codex:** Use **`hardfence` (`mcp-diet` + `token-autopsy`)** para fixar toda a pilha multi-servidor em `387` tokens/rodada.

---

## Perguntas Frequentes (FAQ)

### 1. Por que os benchmarks citam o `comfy-mcp` com 39 ferramentas ≈ `19.341` tokens/rodada enquanto uma sonda v0.10.0 lê `17.510`?
A cifra de `19.341` tokens/rodada é a linha de base travada R2 da estação (`496` em média, `-98,0%` dobrado para `387`, levando a pilha de 6 servidores de `99.331` a `118.672` / `>118.000` tokens/rodada). Reexecutar a sonda diretamente no wheel local `comfy_mcp` v0.10.0 mede `17.510` tokens brutos (`3.909` minificado sobre os `17.510`, mantendo `19.341` como referência oficial R2) nas mesmas `39` ferramentas devido a pequenos ajustes de docstring entre versões.

### 2. Por que não usar apenas compactação estática cega no `comfy-mcp`?
Ferramentas como `validate_workflow` (docstring de `1.259` chars) e `set_workflow_slot` documentam casos extremos críticos em prosa — como os 4 pontos cegos de validação, timeout de execução de `110s` e coerção string-para-booleano de `json.loads` quando não se usa `$defs/SlotOverride`. O `mcp-diet` mantém a partida em `387` tokens enquanto entrega a prosa completa de `Gotchas:` apenas quando o agente descobre essas ferramentas.

### 3. Por que a própria ferramenta `discover` do `comfy-mcp` estourou limites de saída no passado?
Conforme documentado no `comfy_mcp` v0.10.0, retornar por padrão todos os 35 corpos de esquema CLI produzia `~63 KB` brutos (`~109 KB` formatados), ultrapassando limites como `MAX_MCP_OUTPUT_TOKENS` (`25.000`) e causando truncamento no meio do JSON. A trava de `16KB` do `hardfence` protege contra despejos semelhantes em `nodes` ou `search_templates`.

### 4. Como reduzir ainda mais o gasto de tokens em loops de `run_workflow` + `fetch_outputs`?
Sempre defina `exclude_api=True` ao buscar templates locais gratuitos, use objetos `$defs/SlotOverride` em vez de atribuições por string bruta, chame `fetch_outputs` com `out_dir` ou `url_only=True` (evitando inchaço base64 de `inline_images=True`) e dobre esquemas iniciais para `387` tokens para que renderizações de difusão acima de 5 minutos nunca disparem penalidade de `19.341+` tokens por cache expirado.

---

## Benchmarks Relacionados e Navegação

- **Tabela Mestra Principal:** [Benchmark de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- **Resumo da Categoria:** [Benchmark de Tokens MCP de Vídeo e Criação](../roundups/video-mcp-token-benchmark.md)
- **Benchmarks Similares de AIGC e 3D:** [LibTV MCP](../tools/libtv.md) · [Blender MCP](../tools/blender.md) · [Adobe After Effects MCP](../tools/after-effects.md)
- **Índice em Português:** [Índice de Benchmarks em Português](../index.md)
