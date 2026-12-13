[English](../../en/tools/jianying-capcut.md) | [简体中文](../../zh-CN/tools/jianying-capcut.md) | [Benchmark de 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Resumo Vídeo e Criação](../roundups/video-mcp-token-benchmark.md) | [Índice](../index.md)

# Benchmark de Tokens do Jianying / CapCut MCP (`jianying-mcp`): 20 Ferramentas, Armadilhas de Dicionário em Docstrings e Dobramento de 94,2%

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo são avaliadas de forma justa com seus pontos fortes reais, compromissos e links de repositório; as limitações do próprio `hardfence` (apenas `stdio`, exigência de Python `>=3.11`, ausência de Web UI ou proxy HTTP/OAuth e truncamento rígido em `16KB` em vez de recodificação JSON sem perdas) são declaradas explicitamente, e todas as medições locais podem ser reproduzidas offline via `uvx hardfence mcp-audit`.

Na automação de vídeos curtos em chinês, o **Jianying / CapCut MCP** ([`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp)) conecta roteiros em linguagem natural à geração local de rascunhos JSON do Jianying. A extração determinística via AST em Python diretamente do repositório público confirma **20 ferramentas registradas consumindo 6.718 tokens brutos por rodada** (média de **336 tokens por ferramenta**).

Essa cifra de `6.718` tokens esconde um antipadrão clássico de FastMCP: somente `add_text_segment` consome **1.434 tokens** (`21,3%` do servidor) porque sua docstring em chinês embute 30 chaves de dicionário aninhadas dentro da prosa enquanto deixa os parâmetros no JSON Schema como blocos `object` sem tipagem. Reduzir agressivamente as docstrings para `2.347` tokens (`-65,1%`) quebra a precisão dos parâmetros, a menos que você use recuperação sob demanda (`mcp_discover`), que derruba a carga inicial para **387 tokens/rodada (-94,2%)** devolvendo especificações completas quando necessário.

---

## Origem da Medição e Métricas Principais

| Métrica | Valor | Observações |
| :--- | :--- | :--- |
| **Fonte de dados** | **Extração de esquema de repositório público** (`public_repo_extracted`) | Extração determinística por AST das definições `@mcp.tool()` em FastMCP |
| **Referência de evidência** | [`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp) (commit `f312beac6091c9580e85edb4094878916b7b983d`, `jianyingdraft/tool/*.py`) | Fórmula: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Ferramentas expostas** | **20** | Distribuídas em 6 módulos (`draft`, `track`, `video`, `text`, `audio`, `utility`) |
| **Custo bruto de esquema (Camada 1)** | **6.718 tokens/rodada** | Docstrings em chinês UTF-8 multibyte elevam a contagem ponderada por bytes |
| **Média por ferramenta** | **336 tokens** | Puxada para cima por `add_text_segment` (1.434) e `add_video_segment` (937) |
| **Esquema minificado** | **2.347 tokens/rodada** (`-65,1%`) | **Arriscado isoladamente**: remove contratos de dicionário embutidos na prosa |
| **Custo dobrado (`hardfence mcp-diet`)** | **387 tokens/rodada** (`-94,2%`) | `mcp_discover` + `mcp_invoke` devolvem esquema completo sob demanda |
| **Rótulos de diagnóstico de inchaço** | `Verbose prose`, `Deep schemas` | Média de `518,3` chars de descrição (18/20 multiparágrafo); profundidade máxima `4` |

> **Verificação Factual de Escopo:** A inspeção direta de `jianyingdraft/server.py` e `jianyingdraft/tool/*.py` no commit `f312beac6091c9580e85edb4094878916b7b983d` confirma **20 ferramentas implementadas** e **zero ferramentas de adesivo (sticker)**. Embora o `README.md` do repositório cite `add_text_bubble` e `add_text_effect`, nenhuma das duas funções existe em `jianyingdraft/tool/text_tool.py` nem é registrada pelo servidor.

---

## Análise da Arquitetura: 20 Ferramentas Verificadas e a Armadilha da Redução Estática

Nos arquivos `jianyingdraft/tool/*.py`, o servidor implementa uma API sequencial de montagem de rascunhos:

- **`draft_tool.py` (3):** `rules`, `create_draft`, `export_draft`
- **`track_tool.py` (1):** `create_track`
- **`video_tool.py` (8):** `add_video_segment`, `add_video_animation`, `add_video_transition`, `add_video_keyframe`, `add_video_filter`, `add_video_background_filling`, `add_video_mask`, `add_video_effect`
- **`text_tool.py` (2):** `add_text_segment`, `add_text_animation`
- **`audio_tool.py` (4):** `add_audio_segment`, `add_audio_effect`, `add_audio_fade`, `add_audio_keyframe`
- **`utility_tool.py` (2):** `find_effects_by_type`, `parse_media_info`

### As 5 Ferramentas Mais Pesadas em Tokens no `jianying-mcp`

| Posição | Nome da Ferramenta | Bruto | Minificado | Queda | Mecanismo de Inchaço no Esquema e Docstring |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `add_text_segment` | **1.434** | **182** | -87,3% | Docstring em chinês de `2.984` chars embutindo 4 dicionários padrão Python (`style` 12 chaves, `clip_settings` 7 chaves, `border`/`stroke_style` 3 chaves, `background` 8 chaves = **30 chaves aninhadas**) + 4 blocos `Examples:`; o esquema tipa todos os 4 dicts apenas como `anyOf[object, null]` |
| 2 | `add_video_segment` | **937** | **194** | -79,3% | Docstring de `1.815` chars documentando regras de sobreposição `target_start_end` vs. `source_start_end`, dicionário `clip_settings`, formato `ToolResponse` e 4 `Examples:` |
| 3 | `add_video_keyframe` | **522** | **102** | -80,5% | Docstring de `975` chars listando 11 opções de `property_name` (`position_x/y`, `rotation`, `scale_x/y`, `uniform_scale`, `alpha`, `saturation`, `contrast`, `brightness`, `volume`) + regras de exclusão mútua enquanto o esquema deixa `property_name` como `string` simples |
| 4 | `add_audio_segment` | **463** | **174** | -62,4% | Docstring de `599` chars cobrindo `target_start_end`, `source_start_end`, `speed`, `volume` e `change_pitch` |
| 5 | `add_video_mask` | **439** | **197** | -55,1% | Docstring de `469` chars + 10 parâmetros (`video_segment_id`, `mask_type`, `center_x/y`, `size`, `rotation`, `feather`, `invert`, `rect_width`, `round_corner`) |

### Por que a Redução Estática Quebra o `jianying-mcp`
1. **A armadilha da docstring `Dict[str, Any]` (`add_text_segment`: `1.434 → 182`):** Como `font`, `style`, `clip_settings`, `border` e `background` usam `Optional[Dict[str, Any]]`, o FastMCP emite `{"anyOf": [{"type": "object"}, {"type": "null"}]}` sem **nenhum esquema de propriedades aninhadas**. Todas as 30 chaves (`style.max_line_width`, `clip_settings.transform_y`, `background.round_radius`, RGB `[0,1]` vs `#RRGGBB`) existem *somente* dentro da docstring de `2.984` chars. Truncar descrições elimina `-87,3%` dos tokens ao custo de chamadas de estilo quebradas.
2. **Aninhamento `anyOf` de profundidade 4:** `add_audio_effect` (`334 → 126`) e `add_video_effect` (`208 → 111`) usam `Optional[List[Optional[float]]]`, expandindo para JSON Schemas de profundidade 4 (`anyOf → array → items → anyOf[number, null]`).

O dobramento preguiçoso BM25 resolve ambos de forma limpa: `hardfence mcp-diet` mantém todas as 20 ferramentas em **387 tokens/rodada (-94,2%)**, e `mcp_discover("text segment")` devolve a **docstring completa e não truncada de `add_text_segment`** apenas ao posicionar texto.

---

## Análise de Custo em Duas Camadas: Encadeamento de IDs e Catálogos Sem Limite

### Camada 1: Empilhamento Multi-Servidor e Densidade UTF-8
Isolado, o `jianying-mcp` usa `6.718` tokens brutos (`336` por ferramenta em média devido ao texto UTF-8 em chinês de ~3 bytes/caractere). Dentro de uma pilha criativa multi-servidor — por exemplo, ao lado da linha de base residente de 5 servidores (**193 ferramentas = `99.331` → `387` tokens/rodada, `-99,6%`**: `davinci-resolve` 37/39.780; `libtv` 70/38.413; `chrome-devtools` 33/9.165; `editroom` 44/8.502; `gbrain` 9/3.471) ou do `comfy-mcp` (**39 ferramentas ≈ `19.341` tokens/rodada**) — esquemas não dobrados geram rapidamente inchaço na Rodada 1 e expirações do Prompt Cache de 5 minutos.

### Camada 2: Efeito Bola de Neve em `tools/call` e Armadilhas de `limit=None`
A montagem do rascunho encadeia chamadas sequencialmente por múltiplas rodadas:
`rules` → `create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` / `add_*_effect` / `add_video_transition` → `export_draft`.
Cada etapa anexa um JSON `ToolResponse` (`{"success": bool, "message": str, "data": dict, ..._segment_id: str}`) ao histórico. Pior ainda, **`find_effects_by_type(limit=None)`** (`381 → 117`) cobre 15 categorias (`VIDEO_SCENE`, `TransitionType`, `Font`, `TextIntro`, `filter_type`, etc.) e adota `limit=None` por padrão (retornar todos os resultados), arriscando despejos gigantescos de catálogo, enquanto `add_text_animation` devolve `suggestions: all_suggestions` em caso de erro.

---

## Comparação Justa: 6 Soluções para Redução de Tokens MCP

| Solução | Camada e Transporte | Economia Verificada / Relatada | Pontos Fortes | Compromissos Honestos |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1 (`managed-api`, `mcp_toolset`) | **~85%** de redução inicial (Anthropic Engineering) | Zero proxies locais; preserva fronteiras de prompt cache; expande prosa completa de dicionários sob demanda | Preso à Anthropic API e Claude Code (sem Cursor/Codex/Antigravity); transmite payload completo para indexação; sem teto na Camada 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | Camada 1 (`stdio`, `streamable-http`, `sse` + OAuth) | **70%–97%** iniciais; `--shrinkfit` opcional (>20k chars) | Núcleo Rust (`Apache-2.0`) + bindings Python/TS; suporta HTTP/SSE/OAuth; `--shrinkfit` recuperável | Requer binários nativos Rust/PyO3/napi-rs; sem auditoria offline de faturamento nem perícia de colapso de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1 + Segurança (`stdio`, `streamable-http`, `sse`) | Alta redução top-K via BM25 (contorna tetos de 40/128) | Binário Go + Web UI; quarentena TPA e varredura SARIF | Ciclo de vida de daemon e aprovações adicionam peso para scripts solo de rascunho; sem compressão JSON sem perdas na Camada 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Isolamento Camada 1 (`stdio`, `streamable-http`, `sse`) | Depende da granularidade dos workspaces | Web GUI Docker/Node.js com Workspaces isolados e controles por ferramenta | Requer Docker + BD; sem dobramento automático BM25 por rodada dentro de workspace ativo; atrasos de manutenção upstream |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | Camada 2 (`stdio`, Python) | **59,1%** payloads GitHub; **40%–80%+** JSON; **22,6%** custo de resultado MCP | Serialização estrutural sem perdas (`__terse_dict__`, `__terse_table__`); empilha sob dobradores da Camada 1 | **Sem dobramento `tools/list` na Camada 1**; sobrecarga única de formato; requer dobrador da Camada 1 para economia na Rodada 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(autor)* | Camada 1 + Limite `16KB` + Auditoria (`stdio`, Python `>=3.11`) | **94,2%** Jianying (`6.718 → 387`); **99,6%** 5 servidores (`99.331 → 387`) | Python puro stdlib (0 deps, 0 rede auditado por AST); dobramento BM25 `<0.2ms`; trava de `16KB` (`16.384 B`) contém despejos `limit=None`; perícia offline | **Apenas `stdio`** (sem Web UI, HTTP ou OAuth); Python `>=3.11`; truncamento rígido em `16KB` em vez de compactação sem perdas estilo Terse |

---

## Matriz de Decisão por Cenário e Auditoria CLI em 60 Segundos

| Cenário | Melhor Escolha | Justificativa |
| :--- | :--- | :--- |
| **Apenas Claude Code**, zero middleware | **Anthropic Tool Search (`defer_loading`)** | Economia nativa de ~85% com expansão completa de dicionários |
| **Rascunhos locais do Jianying no Cursor / Codex / Claude Code** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Reduz `6.718 → 387` (`-94,2%`), preserva docs completos de `style` no `mcp_discover`, limita despejos `limit=None` em `16KB` |
| **Misturando `jianying-mcp` com MCPs remotos HTTP/OAuth** | **Atlassian Labs `mcp-compressor`** | Suporta Streamable HTTP, SSE, OAuth e `--shrinkfit` |
| **MCPs criativos de terceiros não confiáveis** | **`mcpproxy-go`** | Carregamento preguiçoso BM25 com quarentena TPA e checagens SARIF |
| **Navegar listas completas de `find_effects_by_type` sem truncar** | **Dobrador Camada 1 + `Terse`** | Dobra esquemas enquanto comprime arrays JSON de efeitos sem perdas |

Execute estes três comandos offline (zero chamadas de rede) e sempre passe argumentos explícitos `keyword` + `limit` para `find_effects_by_type`:

```bash
# 1. Mede a sobrecarga inicial de tools/list por servidor
uvx hardfence mcp-audit

# 2. Analisa os últimos 7 dias de sessões de rascunho
uvx hardfence autopsy --days 7

# 3. Dobra servidores stdio locais em .mcp.json para 387 tokens/rodada
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## Perguntas Frequentes (FAQ)

### 1. O repositório `hey-jian-wei/jianying-mcp` inclui ferramentas de sticker ou `add_text_bubble` / `add_text_effect`?
Não. A auditoria de `jianyingdraft/server.py` e `jianyingdraft/tool/*.py` no commit `f312beac6091c9580e85edb4094878916b7b983d` confirma **20 ferramentas implementadas** e **zero ferramentas de sticker**. Embora o `README.md` cite `add_text_bubble` e `add_text_effect`, nenhuma delas existe em `text_tool.py`.

### 2. Por que não usar apenas compactação estática agressiva de docstrings no `jianying-mcp`?
`add_text_segment` (`1.434` tokens brutos) tipa `style`, `clip_settings`, `border` e `background` como `Optional[Dict[str, Any]]` sem subesquemas, documentando todas as 30 chaves aninhadas exclusivamente em prosa. O corte estático (`→ 182`) apaga esses contratos; o `mcp_discover` economiza **94,2%** (`6.718 → 387`) na partida enquanto devolve a documentação completa do dicionário sob demanda.

### 3. O que causa inchaço de resposta na Camada 2 no `jianying-mcp`?
O encadeamento sequencial de IDs entre `create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` → `export_draft` reenvia JSONs `ToolResponse` por múltiplas rodadas, enquanto `find_effects_by_type` usa `limit=None` por padrão (retornando todo o catálogo), arriscando despejos gigantescos de efeitos e fontes.

### 4. Por que o `jianying-mcp` aciona `Deep schemas` com apenas 20 ferramentas?
O FastMCP transforma `Optional[List[Optional[float]]]` (`add_video_effect.params`, `add_audio_effect.params`) em JSON Schemas de profundidade 4 (`anyOf → array → items → anyOf[number, null]`).

### 5. O `jianying-mcp` foi medido localmente ou extraído do repositório público?
Ele é explicitamente rotulado como **Extração de esquema de repositório público** (`public_repo_extracted`), extraído deterministicamente de `hey-jian-wei/jianying-mcp` no commit `f312beac6091c9580e85edb4094878916b7b983d` usando exatamente a mesma fórmula de `schema_minifier.py` das nossas medições locais (`193` ferramentas = `99.331 → 387` tokens/rodada).

---

## Benchmarks Relacionados e Navegação
- [Benchmark Mestre de Consumo de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Resumo de Benchmarks MCP de Vídeo e Criação](../roundups/video-mcp-token-benchmark.md)
- [Benchmark de Tokens do EditRoom MCP](../tools/editroom.md)
- [Benchmark de Tokens do Adobe Premiere Pro MCP](../tools/premiere-pro.md)
- [Benchmark de Tokens do DaVinci Resolve MCP](../tools/davinci-resolve.md)
- [Índice de Benchmarks em Português](../index.md)
